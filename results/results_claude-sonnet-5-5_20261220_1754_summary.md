# Evaluation summary: claude-sonnet-5-5

- Claims scored: 62
- Decision accuracy: 98% (61/62)
- Amount accuracy (claims with an expected amount): 100%
- Cited a correct rule: 100%
- Fully correct (decision + amount + rule): 98%
- Estimated API cost: US$0.22 (about US$0.0036 per claim)
- Average time per claim: 2.0 seconds

## Accuracy by expected decision

| Expected decision | Claims | Correct | Accuracy |
|---|---|---|---|
| ELIGIBLE | 26 | 26 | 100% |
| PARTIALLY_ELIGIBLE | 11 | 11 | 100% |
| INELIGIBLE | 21 | 20 | 95% |
| NEEDS_REVIEW | 4 | 4 | 100% |

## Confusion matrix (rows = expected, columns = predicted)

```
predicted           ELIGIBLE  PARTIALLY_ELIGIBLE  INELIGIBLE  NEEDS_REVIEW
expected                                                                  
ELIGIBLE                  26                   0           0             0
PARTIALLY_ELIGIBLE         0                  11           0             0
INELIGIBLE                 0                   0          20             1
NEEDS_REVIEW               0                   0           0             4
```
