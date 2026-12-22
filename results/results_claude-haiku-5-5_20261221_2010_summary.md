# Evaluation summary: claude-haiku-5-5

- Claims scored: 66 (1 API errors)
- Decision accuracy: 89% (59/66)
- Amount accuracy (claims with an expected amount): 90%
- Cited a correct rule: 98%
- Fully correct (decision + amount + rule): 89%
- Estimated API cost: US$0.02 (about US$0.0002 per claim)
- Average time per claim: 1.8 seconds

## Accuracy by expected decision

| Expected decision | Claims | Correct | Accuracy |
|---|---|---|---|
| ELIGIBLE | 26 | 21 | 81% |
| PARTIALLY_ELIGIBLE | 13 | 12 | 92% |
| INELIGIBLE | 21 | 21 | 100% |
| NEEDS_REVIEW | 6 | 5 | 83% |

## Confusion matrix (rows = expected, columns = predicted)

```
predicted           ELIGIBLE  PARTIALLY_ELIGIBLE  INELIGIBLE  NEEDS_REVIEW  ERROR
expected                                                                         
ELIGIBLE                  21                   0           0             4      1
PARTIALLY_ELIGIBLE         0                  12           0             1      0
INELIGIBLE                 0                   0          21             0      0
NEEDS_REVIEW               0                   1           0             5      0
```
