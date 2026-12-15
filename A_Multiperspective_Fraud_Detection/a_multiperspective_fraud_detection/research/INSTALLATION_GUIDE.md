# SQL and XAMPP installation

Use the [Windows setup guide](../../../README.md) for the default SQL workflow. XAMPP MariaDB 10.11.19 was tested with the MySQL backend. The local-only XAMPP configuration is saved in .private/xampp.json. Back it up with django.key and the matching signed model files. The generated launcher uses the project .venv or the existing user fraudenv fallback.

## Optional SQLite research lab

The following separate workflow uses PowerShell from the folder containing manage.py. Set FRAUD_LOCAL=1 only for the SQLite lab. Remove it to return to SQL. To migrate an existing trusted lab into a newly migrated, empty local project database, first stop Django and back up both databases. Use the same signing key and run the following from the application folder before creating any SQL accounts.

~~~powershell
.\.venv\Scripts\python.exe run_sql.py import_local_lab
~~~

This copies project records, reviews, accounts, signed model versions and evaluation folders. It skips sessions and refuses populated target tables. Sign in again after transfer.

## Clean installation and experiments

~~~powershell
py -3.11 -m venv "$HOME\fraudenv-new"
$py = "$HOME\fraudenv-new\Scripts\python.exe"
& $py -m pip install --upgrade pip
& $py -m pip install --timeout 180 -r requirements.txt
& $py -m pip check
$env:FRAUD_LOCAL='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
& $py manage.py migrate
& $py manage.py check
& $py manage.py makemigrations --check --dry-run
& $py manage.py test -v 2
& $py audit_data.py
& $py legacy_baseline.py
& $py manage.py train_fraud
~~~

Training also runs the full experiment suite. Inspect results/<id>/report.json and the validation criteria before promotion. The next example assumes candidate 1 on a fresh lab. Substitute the printed integer. Each activation requires explicit operator approval. Additional runs receive new IDs. Keep the private model directory and matching database together. Use a separate checkout for a fresh database if you need to retain old result folders.

~~~powershell
& $py manage.py train_fraud --activate 1
& $py manage.py benchmark_fraud
& $py manage.py robust_api
& $py manage.py snapshot_drift
& $py manage.py createsuperuser
$env:DJANGO_DEBUG='1'
& $py manage.py runserver 127.0.0.1:8018 --noreload
~~~

Run the two benchmark commands only on an isolated lab. They exercise Django's local test client and roll back writes. With independently verified feedback, run the following. Approval and rollback both use the activation command with the chosen version ID.

~~~powershell
& $py manage.py train_fraud --feedback
~~~

## Configured MySQL database

Keep a tested backup and rehearse on a clone first. The original Windows dump has lowercase tables, a differently capitalized migration entry and obsolete framework tables. Check table case settings, UTF-8 support, MySQL version compatibility with Django 5.2 and InnoDB before using a restored database. Do not import the dump over existing data. Fresh XAMPP installation was tested. Importing the original historical SQL dump was not tested. The alignment command updates only the inconsistent history spelling when the subsequent migration is present. Password hashing cannot be reversed to plaintext.

~~~powershell
Remove-Item Env:FRAUD_LOCAL -ErrorAction SilentlyContinue
Remove-Item Env:DJANGO_DEBUG -ErrorAction SilentlyContinue
$env:MYSQL_USER=Read-Host 'MySQL user'
$env:MYSQL_PASSWORD=Read-Host 'MySQL password' -MaskInput
& $py manage.py align_legacy
& $py manage.py migrate --plan
& $py manage.py migrate
& $py manage.py check
~~~

Use PowerShell 7 for MaskInput. Database a_multiperspective_fraud_detection on 127.0.0.1 port 3306 remains the default. After migration, train and approve separately in that database. The MySQL model and output subfolders are isolated from the lab. Set a stable protected DJANGO_SECRET_KEY or retain the generated .private/django.key. Changing it invalidates signatures. Never commit it or serve .private, results, database backups or source files over HTTP.
