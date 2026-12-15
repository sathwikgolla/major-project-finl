# Fraud Detection in Multi-Participant E-Commerce Using a Multi-Perspective Method

## Delivery assessment

The original Remote_User and Service_Provider applications now share an offline-trained inference service. The test lab has two trained versions and version 1 active after rollback. No real database was modified. See [architecture](SYSTEM_ARCHITECTURE.md), [inventory](CHANGELOG.md), [audit](PROJECT_AUDIT.md), [run instructions](INSTALLATION_GUIDE.md) and [API](API_DOCUMENTATION.md).

**Research finding.** The selected policy had lower accuracy than the original grouped vote, higher recall and substantially more false alerts. Its ROC AUC was 0.4857. The software supports controlled research. The experiment provides no credible evidence of operational fraud discrimination.

| Feature | Implementation status | Experimental evidence | What was checked |
|---|---|---|---|
| 1. Cached online inference | Implemented and tested | Functional demonstration only | Signed cache, validation, persistence and 30 local requests |
| 2. SHAP | Implemented and tested | Evaluated using actual labelled data | Tree output reconstruction, local grouped effects and three plots |
| 3. Active learning | Implemented and tested | Evaluated using controlled simulation | Queue and equal budgets across five seeds |
| 4. Human review | Implemented and tested | Functional demonstration only | Four statuses, evidence, history, staff restrictions |
| 5. Continuous updating | Implemented but partially tested | Functional demonstration only | Successful independent training runs, feedback selection, missing feedback rejection, injected failure, lock and concurrent scoring. Real feedback impact not evaluated |
| 6. Multi-perspective modelling | Implemented and tested | Evaluated using actual labelled data | Grouped comparison, cross-validation and ablation |
| 7. Tabular ANN | Implemented and tested | Evaluated using actual labelled data | Keras training, early stopping, saved model, holdout and curves |
| 8. E-commerce API and CSV | Implemented and tested | Functional demonstration only | Local JSON, upload, ownership, limits, duplicate handling, export. No external platform |
| 9. Risk scoring | Implemented and tested | Evaluated using actual labelled data | Validation Brier selection and relative risk bands |
| 10. Hybrid anomalies | Implemented and tested | Evaluated using actual labelled data | Isolation Forest and validation-selected OR rule. Live anomalies escalate review separately |
| 11. Drift | Implemented and tested | Evaluated using controlled simulation | KS and JS, monitoring window, snapshot persistence |
| 12. Cost sensitivity | Implemented and tested | Evaluated using controlled simulation | Actual supplied labels with three hypothetical loss scenarios |
| 13. Versioning and rollback | Implemented and tested | Functional demonstration only | Two actual bundles, activation and rollback, corruption, incompatible schema and gate rejection |
| 14. Counterfactual checks | Implemented and tested | Evaluated using controlled simulation | Seven observed-price matches and no-match behavior. Superuser access |
| 15. Defensive robustness | Implemented and tested | Evaluated using controlled simulation | Perturbations, malformed data, duplicates, API responses and escalation |

“Actual labelled data” refers only to the original file. Label correctness is unverified. Testing scope is local SQLite and the Django test client. MySQL upgrade, visual browser QA, distributed concurrency, independent reviewer adjudication and external integration remain unverified.

## Evidence map

[Dataset](DATASET_AUDIT.md) · [Reference](REFERENCE_PAPER_COMPARISON.md) · [Method](RESEARCH_METHODOLOGY.md) · [Results](EXPERIMENTAL_RESULTS.md) · [Tests](TEST_REPORT.md) · [Security](SECURITY_REPORT.md) · [Limitations](RESEARCH_LIMITATIONS.md)

The contribution is a reproducible comparison of identifier-only and transaction-feature approaches alongside a controlled model review workflow. An important negative result is that richer infrastructure and improved recall do not establish stronger discrimination.
