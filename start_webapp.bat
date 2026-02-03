@echo off
echo ========================================
echo    QuicSub Web App Startup Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.10+ from python.org
    pause
    exit /b 1
)

echo.
echo [INFO] Starting QuicSub Web App on port 5000...
echo [INFO] Press Ctrl+C to stop
echo.

python webapp.py

pause
