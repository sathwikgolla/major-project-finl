@echo off
setlocal
cd /d "%~dp0A_Multiperspective_Fraud_Detection\a_multiperspective_fraud_detection" || exit /b 1
set "PYTHONDONTWRITEBYTECODE=1"
set "PY=%USERPROFILE%\fraudenv\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -m venv .venv || goto failure
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --timeout 180 -r requirements.txt || goto failure
"%PY%" setup_xampp.py %* || goto failure
pause
exit /b 0
:failure
echo Setup failed. Check the message above.
pause
exit /b 1
