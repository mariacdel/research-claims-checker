"""
Research Claims Eligibility Checker

Sends expense claims to Claude together with a rulebook and saves a structured decision
for each claim: decision, eligible amount, rules applied and a one-sentence reason.

Examples:
    # Check every claim in the test set (uses your API key and costs a little money)
    python checker.py

    # Test that everything is set up without calling the API (free)
    python checker.py --dry-run

    # Only the first 5 claims, with a cheaper model
    python checker.py --limit 5 --model claude-haiku-5-5

    # Check one claim you type in
    python checker.py --claim 'Taxi from airport to hotel, Toronto' --amount 38 --documentation receipt
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

PROJECT_DIR = Path(__file__).parent
DEFAULT_RULES = PROJECT_DIR / "rules" / "uvic_travel_business_rules.md"
DEFAULT_CLAIMS = PROJECT_DIR / "data" / "test_claims.csv"
RESULTS_DIR = PROJECT_DIR / "results"
DEFAULT_MODEL = "claude-sonnet-5-5"

VALID_DECISIONS = {"ELIGIBLE", "PARTIALLY_ELIGIBLE", "INELIGIBLE", "NEEDS_REVIEW"}

SYSTEM_PROMPT = """You are an experienced research accounting reviewer at a Canadian university.
Your job is to check one expense claim at a time against the rulebook below and decide whether
it can be reimbursed.

How to work:
1. Read the claim, the amount claimed and the documentation provided.
2. Find every rule in the rulebook that applies. Use only the rulebook, not outside knowledge
   of other institutions' policies.
3. Decide on exactly one of: ELIGIBLE, PARTIALLY_ELIGIBLE, INELIGIBLE, NEEDS_REVIEW.
   - ELIGIBLE: the full amount can be reimbursed.
   - PARTIALLY_ELIGIBLE: only part can be reimbursed. Work out the eligible dollar amount.
   - INELIGIBLE: nothing can be reimbursed.
   - NEEDS_REVIEW: a required document or approval is missing, another policy governs the
     expense, or a human judgment call is needed.
4. Do the arithmetic carefully. Show it in the reason when you change an amount.
5. If a detail you would need is not stated, do not assume it is a problem unless the rulebook
   requires that detail to be shown (for example a receipt, an approval or a quote).

Output fields:
- decision: one of the four values above, in capital letters.
- eligible_amount: the dollar amount that can be reimbursed. Use 0 for INELIGIBLE and for
  NEEDS_REVIEW.
- rule_ids: the IDs of every rule you applied, for example ["AIR-2", "AIR-1"].
- reason: one or two plain-language sentences a claimant would understand.

RULEBOOK
========
"""


class ClaimDecision(BaseModel):
    """The structured answer we ask Claude to return for each claim."""

    decision: str = Field(description="ELIGIBLE, PARTIALLY_ELIGIBLE, INELIGIBLE or NEEDS_REVIEW")
    eligible_amount: float = Field(description="Reimbursable amount in dollars; 0 if none or if needs review")
    rule_ids: list[str] = Field(description="IDs of the rules applied, e.g. AIR-2")
    reason: str = Field(description="One or two plain-language sentences explaining the decision")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_claims(path: Path, limit: int | None) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        claims = list(csv.DictReader(f))
    return claims[:limit] if limit else claims


def format_claim(claim: dict) -> str:
    """Builds the message Claude sees. Expected answers are never included."""
    return (
        f"Claim ID: {claim['claim_id']}\n"
        f"Claim type: {claim.get('claim_type', 'travel')}\n"
        f"Description: {claim['description']}\n"
        f"Amount claimed (CAD): ${float(claim['amount_claimed']):,.2f}\n"
        f"Documentation provided: {claim['documentation']}"
    )


def normalize(decision: ClaimDecision) -> ClaimDecision:
    """Cleans small formatting differences, such as 'Eligible' instead of 'ELIGIBLE'."""
    value = decision.decision.strip().upper().replace(" ", "_").replace("-", "_")
    if value not in VALID_DECISIONS:
        value = "NEEDS_REVIEW"
    decision.decision = value
    decision.rule_ids = [r.strip().upper() for r in decision.rule_ids]
    decision.eligible_amount = round(float(decision.eligible_amount), 2)
    return decision


def fake_decision(claim: dict) -> tuple[ClaimDecision, dict]:
    """Used by --dry-run so you can test the whole pipeline without an API key."""
    decision = ClaimDecision(
        decision="NEEDS_REVIEW",
        eligible_amount=0,
        rule_ids=["DRY-RUN"],
        reason="Dry run: no API call was made.",
    )
    return decision, {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}


def check_claim(client, model: str, rules: str, claim: dict) -> tuple[ClaimDecision, dict]:
    """Sends one claim to Claude and returns the parsed decision plus token usage."""
    response = client.messages.parse(
        model=model,
        max_tokens=1024,
        # The rulebook is the same for every claim, so we mark it for prompt caching.
        # After the first claim, Claude reads it from the cache, which is faster and cheaper.
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT + rules,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": format_claim(claim)}],
        output_format=ClaimDecision,
    )

    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"Unexpected stop reason: {response.stop_reason}")

    usage = {
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "cache_read_tokens": getattr(response.usage, "cache_read_input_tokens", 0) or 0,
        "cache_write_tokens": getattr(response.usage, "cache_creation_input_tokens", 0) or 0,
    }
    return normalize(response.parsed_output), usage


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Check expense claims against a rulebook with Claude.")
    parser.add_argument("--claims", type=Path, default=DEFAULT_CLAIMS, help="CSV of claims to check")
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES, help="Rulebook (Markdown)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Claude model (default {DEFAULT_MODEL})")
    parser.add_argument("--limit", type=int, help="Only check the first N claims")
    parser.add_argument("--out", type=Path, help="Where to save results (CSV)")
    parser.add_argument("--dry-run", action="store_true", help="Test the pipeline without calling the API")
    parser.add_argument("--claim", help="Check a single claim description instead of a CSV")
    parser.add_argument("--amount", type=float, default=0.0, help="Amount for --claim")
    parser.add_argument("--documentation", default="receipt", help="Documentation for --claim")
    args = parser.parse_args()

    load_dotenv(PROJECT_DIR / ".env")
    rules = args.rules.read_text(encoding="utf-8")

    client = None
    if not args.dry_run:
        if not os.getenv("ANTHROPIC_API_KEY"):
            sys.exit("No API key found. Add ANTHROPIC_API_KEY to your .env file (see .env.example).")
        from anthropic import Anthropic

        client = Anthropic()

    # Single claim typed on the command line
    if args.claim:
        claim = {
            "claim_id": "MANUAL",
            "claim_type": "travel",
            "description": args.claim,
            "amount_claimed": args.amount,
            "documentation": args.documentation,
        }
        decision, _ = fake_decision(claim) if args.dry_run else check_claim(client, args.model, rules, claim)
        print(f"\nDecision:        {decision.decision}")
        print(f"Eligible amount: ${decision.eligible_amount:,.2f}")
        print(f"Rules:           {', '.join(decision.rule_ids)}")
        print(f"Reason:          {decision.reason}\n")
        return

    claims = load_claims(args.claims, args.limit)
    RESULTS_DIR.mkdir(exist_ok=True)
    model_label = "dry-run" if args.dry_run else args.model
    out_path = args.out or RESULTS_DIR / f"results_{model_label}_{datetime.now():%Y%m%d_%H%M}.csv"

    fields = [
        "claim_id", "decision", "eligible_amount", "rule_ids", "reason", "model",
        "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "seconds", "error",
    ]
    print(f"Checking {len(claims)} claims with {model_label}...")

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, claim in enumerate(claims, start=1):
            start = time.time()
            row = {"claim_id": claim["claim_id"], "model": model_label, "error": ""}
            try:
                if args.dry_run:
                    decision, usage = fake_decision(claim)
                else:
                    decision, usage = check_claim(client, args.model, rules, claim)
                row.update(
                    decision=decision.decision,
                    eligible_amount=decision.eligible_amount,
                    rule_ids=";".join(decision.rule_ids),
                    reason=decision.reason,
                    **usage,
                )
            except Exception as exc:  # keep going if one claim fails
                row.update(decision="ERROR", error=str(exc)[:300])
            row["seconds"] = round(time.time() - start, 2)
            writer.writerow(row)
            print(f"  [{i}/{len(claims)}] {claim['claim_id']}: {row['decision']}")

    print(f"\nSaved results to {out_path}")
    print(f"Next step: python evaluate.py --results \"{out_path}\"")


if __name__ == "__main__":
    main()
