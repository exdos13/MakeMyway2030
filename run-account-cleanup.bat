@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_CMD="
if exist ".venv\Scripts\python.exe" set "PYTHON_CMD=.venv\Scripts\python.exe"
if not defined PYTHON_CMD (
    py -3 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)
if not defined PYTHON_CMD (
    python --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
    echo Python 3 was not found. Install Python 3.10 or later, then see README.md.
    pause
    exit /b 1
)

%PYTHON_CMD% -c "import googleapiclient, google_auth_oauthlib" >nul 2>nul
if errorlevel 1 (
    echo Dependencies are missing. Run these commands from this folder:
    echo   py -3 -m venv .venv
    echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

%PYTHON_CMD% -m account_cleanup.gmail_scan --credentials "%APPDATA%\MakeMyway2030\credentials.json" %*
if errorlevel 1 pause
