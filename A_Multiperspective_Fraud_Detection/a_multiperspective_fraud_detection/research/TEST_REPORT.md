# XAMPP verification, December 15, 2026

A fresh setup on an isolated XAMPP MariaDB 10.11.19 instance applied all migrations and passed the database check. The Django test runner found 17 tests. Sixteen passed and one SQLite-specific historical migration replay was skipped. That replay passed separately on SQLite. The XAMPP application database was checked for registration, login, profile, active model loading, prediction, dashboard and review access with temporary records rolled back. The historical dump was not imported.

The original migrations 0003 and 0007 both tried to add uname after 0002 had created it. State-only operations now preserve the stored column. Windows setup and management commands are documented in the [README](../../../README.md).

## Original SQLite verification log

Windows, Python 3.11. Set FRAUD_LOCAL=1 and use the environment in [installation](INSTALLATION_GUIDE.md). All enhanced database tests used SQLite. No live MySQL writes.

| Command | Observed result |
|---|---|
| python manage.py check before changes | Failed with removed django.conf.urls.url on system Python |
| python -m pip check | No broken requirements in isolated environment |
| python manage.py migrate --skip-checks | Fresh local schema applied. Final test runner replayed migrations on Django 5.2 |
| python manage.py check | No issues |
| python manage.py makemigrations --check --dry-run | No differences |
| python manage.py test -v 2 | 14 passed, 15.433 seconds, including legacy password and phone migration |
| python audit_data.py and python legacy_baseline.py | Audit and three seeded votes generated |
| python manage.py train_fraud | Two completed runs. Same common non-timing comparison metrics |
| python manage.py train_fraud --activate 1 | Approved local candidate. Also exercised activate(2) then activate(1) using the Django shell and verified one active version |
| python manage.py benchmark_fraud | 30 authenticated local calls and dashboard, review and SHAP chart responses checked. Zero persistent predictions after rollback |
| python manage.py robust_api | 12 requests, expected 200 and 400 responses, no 500s |
| python manage.py snapshot_drift | Empty window reported. Snapshot persistence tested in suite |
| python manage.py runserver 127.0.0.1:8018 --noreload | Started with zero check issues |

The first dependency fetch timed out on TensorFlow. The retry succeeded. An early check occurred before pandas finished installing. TensorFlow emitted a compatibility notice for an ignored dataset attribute. Both network runs completed with identical classification metrics. A first benchmark manually closed a test response, which closed the SQLite connection inside the outer transaction. Consuming the streaming response instead fixed it. Empty optional fields were corrected and regression tested.

The suite covers registration, remote and provider login, profile and navigation, legacy XLS and charts, form submission, role and owner boundaries, queue and reviews, alternative access, SHAP additivity, anomaly status, group isolation, snapshots, CSRF, rate limits, invalid and duplicate input, CSV, activation failure, rollback, training lock contention and feedback selection. A real local API exercise ran during the second training job. There was no multi-host load test. In-app browser initialization failed twice because its native bridge rejected the client. No screenshot or pixel-level check is claimed. No commercial service was contacted for scoring.
