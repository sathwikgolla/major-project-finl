@echo off
setlocal
cd /d "%~dp0A_Multiperspective_Fraud_Detection\a_multiperspective_fraud_detection" || exit /b 1
set "PYTHONDONTWRITEBYTECODE=1"
set "PY=%USERPROFILE%\fraudenv\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" run_sql.py createsuperuser --skip-checks
pause
