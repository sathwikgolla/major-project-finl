# Hypothetical costs

Use FP_COST=1 per erroneous alert, REVIEW_COST=0.25 per flagged decision and FN_COST=2 per miss. Search distinct validation scores plus 0, 0.5 and 1. A separate policy evaluates balanced logistic regression at 0.5. The workload below counts alerts only, excluding additional uncertainty reviews. Amount-based realized losses are unavailable.

| Miss cost | Threshold | Standard | Weighted | Optimized | Alerts |
|---|---:|---:|---:|---:|---:|
| 1 | 0.5 | 262 | 323.75 | 262 | 0 |
| 2 | 0.44902 | 524 | 474.75 | 462.25 | 277 |
| 5 | 0 | 1310 | 927.75 | 378 | 512 |

The primary held-out cost is 141 false alert units, 252 missed units and 69.25 review units. Extreme assumptions select all or no alerts. These hypothetical totals do not demonstrate financial savings. [Validation curves](../results/2/cost.png).
