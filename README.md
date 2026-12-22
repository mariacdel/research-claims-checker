# Research Claims Eligibility Checker

An LLM tool that reviews university research expense claims against a university's published
reimbursement policy and explains each decision in plain language. Its decisions are scored against an
expert reviewer's answers to measure how far they can be trusted. In a real deployment, historical claims
that staff have already decided would serve as that answer key.

**Why I built it:** this project grew out of my time in research accounting, where expense reimbursement
is a tedious and often manual process. Universities employ several staff just to keep up with the volume
of claims submitted, each one reviewed by hand against detailed expense rules. I wanted to explore how AI
could process a high volume of claims accurately, while keeping a human in the loop for follow-ups and
exceptions.

**Built by:** Maria Delgado
**Tools:** Python · Claude API (Claude Sonnet 5.5 and Claude Haiku 5.5) · pandas

---

## Results at a glance

| Metric | Claude Sonnet 5.5 |
|---|---|
| Test claims | 66 |
| Fully correct (decision + amount + rule) | **98% (65/66)** |
| Exact reimbursable amount | 100% of claims with an expected amount |
| Cited a correct rule | 100% |
| Cost per claim | about US$0.004 |
| Time per claim | about 2 seconds |

**Headline:** The checker agreed with expert review on 65 of 66 test claims, including the exact
reimbursable amount on every partially eligible claim, at under half a cent per claim. It never paid a
claim that should have been rejected and never rejected a claim that should have been paid.

<!-- Add the Power BI dashboard screenshot here when it is ready:
![Results dashboard](images/dashboard.png) -->

## The problem

Research accounting teams review thousands of travel and business expense claims a year against detailed
policy: meal time cut-offs, per diem rates, tip limits, Business Class conditions, missing-receipt
procedures and a long list of non-allowable items. Most claims are routine, but each still needs a careful
read, and small issues (an alcohol charge on a meal receipt, a per diem claimed for a colleague, fuel
claimed on top of mileage) are easy to miss.

The goal: a first-pass reviewer that applies the policy consistently, explains its reasoning, and sends
anything uncertain to a person.

## How it works

```mermaid
flowchart LR
    A[Test claims CSV] --> C[checker.py]
    B[Rulebook .md] --> C
    C -->|claim + rulebook| D[Claude API]
    D -->|structured decision| C
    C --> E[Results CSV]
    E --> F[evaluate.py]
    A -->|answer key| F
    F --> G[Scores, mistakes, dashboard]
```

1. **Rulebook.** The University of Victoria's public Travel and Business Expense Policy (FM5610) and its
   procedures, rewritten as numbered plain-language rules (for example `AIR-2` for Business Class
   conditions) so every decision cites its source.
2. **Checker.** For each claim, `checker.py` sends Claude the instructions, the rulebook and the claim.
   Structured outputs force a consistent answer format, and prompt caching reuses the rulebook across
   claims to reduce cost.
3. **Evaluation.** `evaluate.py` compares each decision with an expert answer key and reports decision,
   amount and rule accuracy, a confusion matrix, and a list of every mistake.

### Example

**Claim C63:** Three-day conference in Toronto. Claims dinner per diems for all three nights ($126) plus
incidentals for three full days ($60). The attached conference program shows a banquet dinner was included
on the second night. Amount claimed: $186.

| Field | Checker output |
|---|---|
| Decision | `PARTIALLY_ELIGIBLE` |
| Eligible amount | $144.00 |
| Rules | `MEAL-1`, `MEAL-2`, `INC-1` |
| Reason | "The banquet dinner on the second night was already provided by the conference, so that $42 dinner per diem is removed, leaving two dinner per diems of $84 ($42 x 2). The three incidentals per diems of $60 ($20 x 3) are allowed without receipts, so the reimbursable total is $84 + $60 = $144.00." |

*(Output from Claude Haiku 5.5; both models decided this claim correctly.)*

## Evaluation

### Test set

66 made-up claims covering routine cases, edge cases and traps. I reviewed every expected answer against
how claims were actually decided in practice, and added claims based on situations I handled.

| Expected decision | Claims | Examples |
|---|---|---|
| Eligible | 26 | Economy airfare, conference registration, mileage at the CRA rate, pickup truck rented to carry field equipment |
| Partially eligible | 13 | Alcohol on a meal receipt, tip over 15%, luxury rental limited to the compact rate, conference banquet already provided |
| Ineligible | 21 | First Class, lounge passes, passport fees, claims submitted after the fiscal year-end |
| Needs review | 6 | Missing receipt with no declaration, credit card slip instead of an itemized receipt, hospitality |

### Results by round

| Round | Change | Claims | Fully correct (Sonnet) |
|---|---|---|---|
| 1 | Baseline after my review of the answer key; rewrote the late-claim rule (`SUB-1`) and the rental vehicle rule (`VEH-1`) to match practice | 62 | 98% (61/62) |
| 2 | Added four deliberately ambiguous claims (C63–C66) | 66 | 98% (65/66) |

The only Sonnet miss in round 2 was **C66**: a stay at the official conference hotel ($389 a night) when a
nearby standard room cost about $220. I expected this claim to go to a reviewer; both models instead paid
the standard-room rate. That is a defensible reading of the accommodation rule, and it shows where the rule
needs to say explicitly how conference hotels are treated.

### Model comparison

| | Claude Sonnet 5.5 | Claude Haiku 5.5 |
|---|---|---|
| Fully correct | 98% (65/66) | 89% (59/66) |
| Eligible claims decided correctly | 26/26 | 21/26 |
| Ineligible claims decided correctly | 21/21 | 21/21 |
| Cost per claim | about US$0.0037 | about US$0.0002 |
| Time per claim | 1.8 seconds | 1.8 seconds |

Haiku cost about 18 times less but made more mistakes. **The kind of mistake matters more than the
count:**

| Haiku mistake | Claims | Cost of the mistake |
|---|---|---|
| Sent a payable claim to review | 5 | Low: a reviewer spends a minute confirming it |
| Decided a claim that should have gone to review | 1 (C66, same as Sonnet) | Medium |
| Incomplete reply from the API | 1 | None: retried automatically in later runs |
| Paid an ineligible claim, or rejected an eligible one | **0** | High: none occurred |

Reading Haiku's reasons showed that most of its misses had **one cause**: it treated "approval not
mentioned" as "approval missing", although claims normally reach a reviewer after approval routing.
One clarifying sentence in the approval rule (`APP-1`) addresses this.

### Consistency

LLM answers can change between identical runs on borderline claims.

- **Sonnet** changed its decision on one claim across runs: the First Class flight (C04) moved between
  INELIGIBLE and NEEDS_REVIEW, reasoning that the Economy portion of the fare might still be payable.
- **Haiku** changed its decision on 5 of 64 claims between two identical runs (C13, C16, C40, C49, C62),
  almost always flipping into or out of NEEDS_REVIEW.

The cheaper model is less consistent, and its uncertainty shows up as extra flags for review, which is
the safer direction for a tool like this.

## What I learned

- **Written policy and real practice differ, and the rulebook has to capture practice.** The policy says
  claims should be submitted within 30 days; in practice, claims within the same fiscal year were processed
  and March 31 was the firm cut-off. Rewriting that rule fixed the model's answers.
- **Missing exceptions show up as model errors.** The rental rule only allowed larger vehicles for groups
  or local conditions; real practice also allowed them for carrying field equipment.
- **Read the model's reasons, not just its score.** Most of Haiku's mistakes traced back to one
  assumption about approvals, which a single sentence in the rulebook can correct.
- **Judge errors by their cost.** Neither model ever paid an ineligible claim or rejected an eligible
  one; their mistakes leaned toward sending claims to a person, which is what a first-pass tool should do
  when unsure.
- **LLM answers can vary between runs on borderline cases**, so accuracy should be measured over several
  runs, and ambiguous rules should be made explicit.
- **Production code has to expect imperfect replies.** The API occasionally returned an incomplete
  answer, so the checker now retries a failed claim automatically.

## Limitations

- The test claims are made up, and the rulebook and most claims were written together, so the clear-cut
  claims fit the rules well. Accuracy on real, messier claims would likely be lower.
- 66 claims is a small test set; a single claim changes accuracy by about 1.5 percentage points.
- The rulebook covers UVic's own travel and business expense policy only. Funder-specific rules, such as
  Tri-Agency, are not yet included.
- The tool is designed to support a reviewer, not replace one.

## How this would be used in practice

1. **Evaluate on historical claims.** Run the checker on past claims that staff already decided, with a
   privacy review first (BC public bodies fall under FIPPA).
2. **Deploy as a first pass.** Staff confirm every denial or reduction and handle all needs-review claims,
   such as chasing a missing receipt.
3. **Monitor.** Compare a monthly sample of final staff decisions with the checker's to catch drift.

## Project structure

```
research-claims-checker/
├── rules/uvic_travel_business_rules.md   # the rulebook
├── data/test_claims.csv                  # test claims with expert answers
├── checker.py                            # sends claims to Claude, saves decisions
├── evaluate.py                           # scores decisions against the answer key
├── results/                              # results, scores and mistakes from each run
├── CHANGELOG.md                          # what changed each round and why
└── requirements.txt
```

## Run it yourself

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # add your Anthropic API key
python checker.py --dry-run        # free test, no API call
python checker.py                  # check all claims
python evaluate.py --results results/RESULTS_FILE.csv
```

Replace `RESULTS_FILE` with the file name the checker prints when it finishes. To use the cheaper model,
add `--model claude-haiku-5-5`.

Check a single claim:

```bash
python checker.py --claim 'Taxi from airport to hotel, Toronto' --amount 38 --documentation receipt
```

## Next steps

- **Round 3:** apply the approval clarification (`APP-1`) and decide how conference hotels are treated
  (`HOT-1`), then rerun both models.
- **Tri-Agency rules:** add the Tri-Agency Guide on Financial Administration as a second rulebook that
  overrides university rules where funder terms differ, as the UVic policy requires.
- **Receipt images:** read itemized receipts directly instead of relying on typed descriptions.
- **Dashboard:** a Power BI view of accuracy by rule area and model.

## About

I'm a data and business analyst with an MSc in Data Science & Analytics (University of Calgary) and a
background in research finance and healthcare analytics. Contact: camilamdelgado@hotmail.com

*This is an independent portfolio project. It uses only publicly available UVic policy documents and
made-up claims, contains no real claim data, and is not affiliated with or endorsed by the University of
Victoria.*
