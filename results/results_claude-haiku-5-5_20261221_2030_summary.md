# Evaluation summary: claude-haiku-5-5

- Claims scored: 66 (1 API errors)
- Decision accuracy: 85% (56/66)
- Amount accuracy (claims with an expected amount): 85%
- Cited a correct rule: 98%
- Fully correct (decision + amount + rule): 85%
- Estimated API cost: US$0.02 (about US$0.0002 per claim)
- Average time per claim: 1.8 seconds

## Accuracy by expected decision

| Expected decision | Claims | Correct | Accuracy |
|---|---|---|---|
| ELIGIBLE | 26 | 19 | 73% |
| PARTIALLY_ELIGIBLE | 13 | 11 | 85% |
| INELIGIBLE | 21 | 21 | 100% |
| NEEDS_REVIEW | 6 | 5 | 83% |

## Confusion matrix (rows = expected, columns = predicted)

```
predicted           ELIGIBLE  PARTIALLY_ELIGIBLE  INELIGIBLE  NEEDS_REVIEW  ERROR
expected                                                                         
ELIGIBLE                  19                   0           0             6      1
PARTIALLY_ELIGIBLE         0                  11           0             2      0
INELIGIBLE                 0                   0          21             0      0
NEEDS_REVIEW               0                   1           0             5      0
```
