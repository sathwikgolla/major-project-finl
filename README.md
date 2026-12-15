# Fraud Detection in Multi-Participant E-Commerce Using a Multi-Perspective Method

Django application with a remote-user transaction form, staff review dashboard, JSON and CSV scoring, offline training, signed model versions and reproducible experiments. The default database uses the Django MySQL backend with XAMPP MariaDB.

## Windows quick start

Install [64-bit Python 3.11](https://www.python.org/downloads/windows/) with the Python launcher and [XAMPP for Windows](https://www.apachefriends.org/download.html) with **MariaDB 10.5 or newer**. Tested with XAMPP 8.4.28 and MariaDB 10.11.19. Older packages containing MariaDB 10.4 are incompatible with Django 5.2. Clone into a short writable path such as D:\projects\fraud. Keep the project outside htdocs.

1. Open the XAMPP Control Panel. Start **MySQL** once. Apache is optional for [phpMyAdmin](http://127.0.0.1/phpmyadmin/). Keep these development services restricted to localhost.
2. Run **Setup-XAMPP.cmd** from the repository root. It creates a Python environment, installs the pinned packages, asks for your local database root password and creates a fresh database and a dedicated application login. Press Enter only if the current local root password is blank. The first install downloads TensorFlow and other large packages. Allow several GB of free space.
3. Run **Create-Administrator.cmd** and enter your own Django administrator credentials. These are separate from the database login.
4. Run **Train-SQL.cmd** and wait for the candidate number. This generates a local signed model and research plots. The historical results included in Git are for comparison only.
5. Run **Run-SQL.cmd**. Visit [Service Provider login](http://127.0.0.1:8018/serviceproviderlogin/) and open the [research dashboard](http://127.0.0.1:8018/research/). Review the candidate and select **Approve and activate** for local research. A fresh database has no active model until approval.
6. Open [registration](http://127.0.0.1:8018/Register1/) and [remote login](http://127.0.0.1:8018/login/) to submit transactions. See the [API guide](A_Multiperspective_Fraud_Detection/a_multiperspective_fraud_detection/research/API_DOCUMENTATION.md) for example fields.

For later launches run **Run-SQL.cmd**. It checks the SQL connection and starts the configured XAMPP database if the port is free. Do not start a second MySQL process. Ctrl+C stops Django. Use the XAMPP Control Panel to stop its services. Reset-Password.cmd is an interactive local operator tool for either account type. Protect filesystem access to the project.

## Database and setup

The default installation path is C:\xampp and port 3306. For another installation run the following from PowerShell at the repository root, adjusting the path and port.

~~~powershell
.\Setup-XAMPP.cmd --xampp "D:\xampp" --port 3307
~~~

The setup uses [create_database.sql](A_Multiperspective_Fraud_Detection/Database/create_database.sql) and Django migrations. [schema.sql](A_Multiperspective_Fraud_Detection/Database/schema.sql) is a structure-only reference. **Do not import it before running migrations.** Existing databases are protected from automatic replacement. A second checkout on the same PC should use a separate SQL instance or restore its matching private configuration, artifacts and results from a trusted backup. Do not upload or share the .private directory.

For manual commands, enter the application directory after setup.

~~~powershell
Set-Location .\A_Multiperspective_Fraud_Detection\a_multiperspective_fraud_detection
$py = ".\.venv\Scripts\python.exe"
& $py run_sql.py check --database default
& $py run_sql.py migrate
& $py run_sql.py train_fraud
# Replace 1 with the reviewed candidate ID
& $py run_sql.py train_fraud --activate 1
& $py run_sql.py
~~~

The SQL app account is restricted to the project database. For tests that create and destroy a separate database use an isolated installation with test database privileges, or use SQLite with the following commands.

~~~powershell
$env:FRAUD_LOCAL='1'
& $py manage.py test -v 2
~~~

## Research context

The supplied labels have uncertain provenance. The selected policy achieved 47.85% accuracy and ROC AUC 0.4857 in the grouped holdout. Scores are experimental. Do not use this demo to approve or deny real transactions.

- [Implementation and evidence](A_Multiperspective_Fraud_Detection/a_multiperspective_fraud_detection/research/FEATURE_IMPLEMENTATION_REPORT.md)
- [Experimental results](A_Multiperspective_Fraud_Detection/a_multiperspective_fraud_detection/research/EXPERIMENTAL_RESULTS.md)
- [Setup and testing details](A_Multiperspective_Fraud_Detection/a_multiperspective_fraud_detection/research/INSTALLATION_GUIDE.md)

The repository excludes personal account records, the original credential-bearing database dump, secrets, private signing material, Python environments, local serving bundles and XAMPP binaries. No default web credentials are provided.
