"""
Scores the checker's results against the expected answers in the test set.

Example:
    python evaluate.py --results results/results_claude-sonnet-5-5_20270110_1930.csv

Writes three files next to the results file:
    *_scored.csv      every claim with expected vs predicted side by side (good for Power BI)
    *_mistakes.csv    only the claims the checker got wrong
    *_summary.md      headline numbers you can put in your README
"""

import argparse
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).parent
DEFAULT_CLAIMS = PROJECT_DIR / "data" / "test_claims.csv"
ORDER = ["ELIGIBLE", "PARTIALLY_ELIGIBLE", "INELIGIBLE", "NEEDS_REVIEW"]

# Approximate list prices in USD per million tokens (input, output).
# Check the Claude pricing page for current prices; the Console billing page shows what you actually paid.
PRICES = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
CACHE_READ_FACTOR = 0.1   # cached input is billed at a fraction of the normal input price
CACHE_WRITE_FACTOR = 1.25  # writing to the cache costs a bit more than normal input


def split_rules(value) -> set[str]:
    if pd.isna(value) or value == "":
        return set()
    return {r.strip().upper() for r in str(value).split(";") if r.strip()}


def estimate_cost(df: pd.DataFrame) -> float | None:
    model = df["model"].dropna().iloc[0] if "model" in df and not df["model"].dropna().empty else None
    if model not in PRICES:
        return None
    price_in, price_out = PRICES[model]
    total = (
        df["input_tokens"].fillna(0).sum() * price_in
        + df.get("cache_read_tokens", pd.Series(0)).fillna(0).sum() * price_in * CACHE_READ_FACTOR
        + df.get("cache_write_tokens", pd.Series(0)).fillna(0).sum() * price_in * CACHE_WRITE_FACTOR
        + df["output_tokens"].fillna(0).sum() * price_out
    )
    return total / 1_000_000


def main() -> None:
    parser = argparse.ArgumentParser(description="Score checker results against expected answers.")
    parser.add_argument("--results", type=Path, required=True, help="Results CSV from checker.py")
    parser.add_argument("--claims", type=Path, default=DEFAULT_CLAIMS, help="Test set with expected answers")
    args = parser.parse_args()

    expected = pd.read_csv(args.claims)
    results = pd.read_csv(args.results)
    df = expected.merge(results, on="claim_id", how="inner")
    if df.empty:
        raise SystemExit("No matching claim IDs between the results and the test set.")

    # 1. Decision accuracy: did it pick the right category?
    df["decision_correct"] = df["expected_decision"] == df["decision"]

    # 2. Amount accuracy: when an amount is expected, is it within one cent?
    has_amount = df["expected_decision"] != "NEEDS_REVIEW"
    df["amount_correct"] = pd.NA
    df.loc[has_amount, "amount_correct"] = (
        (df.loc[has_amount, "expected_eligible_amount"].astype(float)
         - df.loc[has_amount, "eligible_amount"].fillna(-1).astype(float)).abs() <= 0.01
    )

    # 3. Rule citation: did it cite at least one of the expected rules?
    df["rule_match"] = [
        bool(split_rules(exp) & split_rules(got)) for exp, got in zip(df["expected_rules"], df["rule_ids"])
    ]

    # 4. Fully correct: right decision, right amount (where one applies) and a matching rule
    df["fully_correct"] = df["decision_correct"] & df["rule_match"] & df["amount_correct"].fillna(True).astype(bool)

    n = len(df)
    errors = int((df["decision"] == "ERROR").sum())
    decision_acc = df["decision_correct"].mean()
    amount_rows = df[has_amount]
    amount_acc = amount_rows["amount_correct"].astype(bool).mean() if len(amount_rows) else float("nan")
    rule_acc = df["rule_match"].mean()
    full_acc = df["fully_correct"].mean()

    by_class = (
        df.groupby("expected_decision")["decision_correct"]
        .agg(["count", "sum", "mean"])
        .reindex(ORDER)
        .dropna(how="all")
    )
    confusion = pd.crosstab(
        df["expected_decision"], df["decision"], rownames=["expected"], colnames=["predicted"]
    ).reindex(index=ORDER, fill_value=0)
    confusion = confusion.reindex(columns=[c for c in ORDER + ["ERROR"] if c in confusion.columns])

    cost = estimate_cost(df)
    model = df["model"].dropna().iloc[0] if not df["model"].dropna().empty else "unknown"

    # Print and save a summary
    lines = [
        f"# Evaluation summary: {model}",
        "",
        f"- Claims scored: {n}" + (f" ({errors} API errors)" if errors else ""),
        f"- Decision accuracy: {decision_acc:.0%} ({int(df['decision_correct'].sum())}/{n})",
        f"- Amount accuracy (claims with an expected amount): {amount_acc:.0%}",
        f"- Cited a correct rule: {rule_acc:.0%}",
        f"- Fully correct (decision + amount + rule): {full_acc:.0%}",
    ]
    if cost is not None:
        lines.append(f"- Estimated API cost: US${cost:.2f} (about US${cost / n:.4f} per claim)")
    if "seconds" in df:
        lines.append(f"- Average time per claim: {df['seconds'].mean():.1f} seconds")
    lines += [
        "",
        "## Accuracy by expected decision",
        "",
        "| Expected decision | Claims | Correct | Accuracy |",
        "|---|---|---|---|",
    ]
    for label, row in by_class.iterrows():
        lines.append(f"| {label} | {int(row['count'])} | {int(row['sum'])} | {row['mean']:.0%} |")
    lines += ["", "## Confusion matrix (rows = expected, columns = predicted)", "", "```", confusion.to_string(), "```", ""]

    summary = "\n".join(lines)
    print(summary)

    stem = args.results.with_suffix("")
    df.to_csv(f"{stem}_scored.csv", index=False)
    mistakes = df[~df["fully_correct"]][
        ["claim_id", "description", "amount_claimed", "expected_decision", "decision",
         "expected_eligible_amount", "eligible_amount", "expected_rules", "rule_ids", "reason"]
    ]
    mistakes.to_csv(f"{stem}_mistakes.csv", index=False)
    Path(f"{stem}_summary.md").write_text(summary, encoding="utf-8")
    print(f"\nSaved {stem.name}_scored.csv, _mistakes.csv and _summary.md in {stem.parent}")
    print(f"{len(mistakes)} claims to look at in the mistakes file.")


if __name__ == "__main__":
    main()
