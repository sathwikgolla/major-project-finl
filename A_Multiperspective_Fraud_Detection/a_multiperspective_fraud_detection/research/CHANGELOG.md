# Changes from b76c068

Modified Remote_User models, views, tests and header, Service_Provider models, views, tests, header and legacy chart escaping, project settings and URL configuration. Replaced request-time fitting with versioned inference and retained the original ML path in legacy_baseline.py. Historical records and input files were preserved.

Added Remote_User migration 0008 and Service_Provider 0001, features.py, experiments.py, inference.py, monitor.py, lifecycle.py, api.py, desk.py, routes.py, provider templates panel.html, desk.html and review.html. Added management commands align_legacy, train_fraud, benchmark_fraud, robust_api and snapshot_drift. Added .gitignore, requirements.txt, audit_data.py, research and results. Private keys, local database, locks and serving artifacts are ignored.

Django 5.2 and Python 3.11 are the tested combination. New components include XGBoost, SHAP, TensorFlow/Keras, Matplotlib and SciPy. Joblib persists scikit-learn preprocessing and models. See requirements.txt for the environment pins. No push or external deployment.
