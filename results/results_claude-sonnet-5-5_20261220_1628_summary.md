# Evaluation summary: claude-sonnet-5-5

- Claims scored: 5
- Decision accuracy: 100% (5/5)
- Amount accuracy (claims with an expected amount): 100%
- Cited a correct rule: 100%
- Fully correct (decision + amount + rule): 100%
- Estimated API cost: US$0.03 (about US$0.0070 per claim)
- Average time per claim: 3.1 seconds

## Accuracy by expected decision

| Expected decision | Claims | Correct | Accuracy |
|---|---|---|---|
| ELIGIBLE | 2 | 2 | 100% |
| PARTIALLY_ELIGIBLE | 1 | 1 | 100% |
| INELIGIBLE | 2 | 2 | 100% |

## Confusion matrix (rows = expected, columns = predicted)

```
predicted           ELIGIBLE  PARTIALLY_ELIGIBLE  INELIGIBLE
expected                                                    
ELIGIBLE                   2                   0           0
PARTIALLY_ELIGIBLE         0                   1           0
INELIGIBLE                 0                   0           2
NEEDS_REVIEW               0                   0           0
```
