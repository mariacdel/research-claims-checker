# Evaluation summary: claude-sonnet-5-5

- Claims scored: 66
- Decision accuracy: 98% (65/66)
- Amount accuracy (claims with an expected amount): 100%
- Cited a correct rule: 100%
- Fully correct (decision + amount + rule): 98%
- Estimated API cost: US$0.24 (about US$0.0037 per claim)
- Average time per claim: 1.8 seconds

## Accuracy by expected decision

| Expected decision | Claims | Correct | Accuracy |
|---|---|---|---|
| ELIGIBLE | 26 | 26 | 100% |
| PARTIALLY_ELIGIBLE | 13 | 13 | 100% |
| INELIGIBLE | 21 | 21 | 100% |
| NEEDS_REVIEW | 6 | 5 | 83% |

## Confusion matrix (rows = expected, columns = predicted)

```
predicted           ELIGIBLE  PARTIALLY_ELIGIBLE  INELIGIBLE  NEEDS_REVIEW
expected                                                                  
ELIGIBLE                  26                   0           0             0
PARTIALLY_ELIGIBLE         0                  13           0             0
INELIGIBLE                 0                   0          21             0
NEEDS_REVIEW               0                   1           0             5
```
