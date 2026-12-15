# Calibration

| Method | Validation Brier | Test Brier | Test log loss |
|---|---:|---:|---:|
| Raw | 0.25979 | 0.26895 | 0.73533 |
| Sigmoid | 0.24965 | 0.25376 | 0.70071 |
| Isotonic | 0.25813 | 0.26265 | 0.90456 |

Sigmoid was selected by validation Brier. At 0.5 it classified all test examples as negative. The cost threshold was 0.44902. Relative band cut points were 44.40, 45.64 and 46.73 out of 100. LOW_Q, HIGH_Q and CRITICAL_Q configure the validation quantiles. These compressed categories are experimental prioritization aids. The test Brier exceeds the 0.25 loss of a constant 0.5 forecast. See [reliability diagram](../results/2/calibration.png).
