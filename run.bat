@echo off
:: Self-elevate to admin if not already
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting admin rights...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

:: First run: create venv if missing
if not exist ".venv\Scripts\python.exe" (
    echo Setting up virtual environment...
    python -m venv .venv
    .venv\Scripts\pip install keyboard pygetwindow rich
    echo.
)

echo Starting Rubberstamper...
.venv\Scripts\python rubberstamper.py
pause
