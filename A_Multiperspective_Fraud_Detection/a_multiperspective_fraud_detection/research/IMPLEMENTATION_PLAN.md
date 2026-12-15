# Implementation sequence

1. Checkpoint b76c068, audit Django and the CSV, reproduce the old vote.
2. Split by ID, fit training-only transformations and compare models.
3. Fit the tabular network, calibration candidates and anomaly model.
4. Persist authenticated bundles and compute local and global SHAP.
5. Separate predictions, reviews, verified labels and training runs.
6. Gate activation, evaluate costs and monitor distributions.
7. Bound reviewer-only alternatives and simulate input changes.
8. Integrate JSON, CSV, dashboard and existing forms.
9. Replay migrations and test authentication, inference, failure and rollback.
10. Save reproducible evidence and separate limitations from findings.

See FEATURE_IMPLEMENTATION_REPORT.md for completed scope and evidence levels. No external deployment or data replacement.
