# Experimental results

The dataset has 2,606 rows, 20 columns, 1,362 zeros and 1,244 ones. All 2,606 identifiers resemble network flow tuples. There are 2,535 unique IDs, 55 repeated groups, 31 groups with conflicting labels and no exact duplicate rows. April 29–30, 2022 are the only dates. There are 170 missing amounts and 252 zero quantities. See [full audit](DATASET_AUDIT.md).

## Held-out sample of 512 rows

| Model or policy | Accuracy | Recall | F1 | ROC AUC |
|---|---:|---:|---:|---:|
| Training majority | 48.83% | 0 | 0 | 0.5000 |
| Original grouped vote | 49.41% | 0.2748 | 0.3573 | 0.4948 |
| Raw XGBoost | 49.02% | 0.3397 | 0.4055 | 0.4857 |
| ANN | 50.59% | 0.2710 | 0.3595 | 0.4975 |
| Selected calibrated policy | 47.85% | 0.5191 | 0.5046 | 0.4857 |
| Hybrid rule | 48.44% | 0.6374 | 0.5585 | 0.4857 |

The selected policy produced 109 true negatives, 141 false positives, 126 false negatives and 136 true positives. Precision 0.4910, F2 0.5132, MCC −0.0451, AP 0.5241, FPR 0.5640, FNR 0.4809. The original vote had 69 false positives. The apparent recall improvement comes with twice as many false alerts. No meaningful superiority is established.

## Twelve experiments

1. Order vote versus multi-attribute models used identical held-out groups. The historical row-split vote ranged from 50.00% to 53.26%. See [all metrics and fold variation](MODEL_COMPARISON.csv).
2. The ANN was close to chance. See [learning curves](../results/2/learning.png), [classification report](../results/2/ann.txt) and [comparison](../results/2/comparison.png).
3. [Ablation](ABLATION_STUDY.csv) yielded raw accuracy from 46.09% without financial features to 48.24% without temporal features, versus 49.02% full. No causal inference follows.
4. Three original ML-path reproductions in the new environment took 1,542.04, 843.98 and 1,072.41 ms. The [30-request local client run](../results/1/requests.csv) averaged 79.72 ms, median 76.59 and p95 112.39. Cold load 180.07 ms, median load 0.40 ms, median prediction 50.24 ms and median SHAP 4.91 ms. The old path measured fitting, CSV and scoring only. The new path includes authentication middleware, validation, scoring, explanation and transactional writes without network or durable outer commit. These are different timing boundaries, not production throughput.
5. [Calibration](CALIBRATION_REPORT.md) improved Brier versus raw XGBoost. Discrimination remained weak.
6. Isolation alone had AUC 0.4870 and F1 zero at the default cutoff. The hybrid increased F2 from 0.5132 to 0.6033 while FPR rose to 0.676. Online anomaly review stays independent of the supervised decision.
7. [Simulated active learning](ACTIVE_LEARNING_REPORT.md) did worse than random selection on mean F1.
8. No actual verified feedback was available. Before/after effectiveness was not evaluated.
9. [Assumed decision costs](COST_SENSITIVE_ANALYSIS.md) show the sensitivity to missed fraud costs.
10. [Controlled shift](DRIFT_ANALYSIS_REPORT.md) produced a large amount distribution warning.
11. [Robustness](ROBUSTNESS_TEST_REPORT.md) shows unstable decisions under plausible changes.
12. On 100 held-out rows, summed grouped SHAP and the base value reconstructed raw XGBoost probabilities after sigmoid with maximum absolute error 1.19e-7. Run 2 mean explanation time was 5.51 ms on 40 valid inputs. Seven test records had a different observed training amount within 10% for the same style, category, size, payment, quantity and currency. Two decisions changed. Mean absolute contribution change summed over features was 0.3849 log-odds units. Mean paired analysis time was 119.58 ms. Other fields stayed fixed. Matches are sparse and price plausibility does not establish intent.

Run 2 is the reference for model tables and plots. Run 1 supplied API timing and defensive requests. All common non-timing comparison metrics agreed exactly. [Run metadata](../results/2/report.json) contains parameters, fingerprint, validation, cost, drift and stability details. No sampled record was committed to the live queue.
