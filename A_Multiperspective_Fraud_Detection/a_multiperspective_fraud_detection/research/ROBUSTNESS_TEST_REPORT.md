# Defensive robustness

Fixed original labels under simulated feature changes provide stress checks only. Stability is agreement with the original decision. The encoder can impute absent amounts offline even though live validation rejects them.

| Simulation | Stability | Accuracy | FP | FN |
|---|---:|---:|---:|---:|
| Original | 1.0000 | 0.4785 | 141 | 126 |
| Five percent amount perturbation | 0.7617 | 0.5137 | 132 | 117 |
| Amount distribution shift | 0.6055 | 0.4980 | 79 | 178 |
| Novel category | 0.9316 | 0.4805 | 142 | 124 |
| Missing amount | 0.7344 | 0.5098 | 179 | 72 |
| Extreme amount | 0.5469 | 0.4980 | 38 | 219 |

The validator rejected all 2,676 malformed variants with zero unexpected exceptions. A separate [API run](../results/1/api_checks.json) rejected 7/12 requests, covering all deliberately invalid cases. Five valid responses represented four distinct stored records before rollback. Zero responses were server errors. Fixed tests also cover CSRF, unauthorized access, invalid upload size and schema, malformed UTF-8, duplicates and missing artifacts.

Do not automate adverse decisions. The system bounds numeric inputs, validates at ingestion, uses unknown-safe encoders, routes unsupported inputs to review and deduplicates exact normalized submissions. Improve upstream data contracts and collect independently reviewed outcomes before revisiting model stability.
