@echo off
chcp 65001 >nul
title Install dependencies
cd /d "%~dp0"
echo ============================================
echo   Installing Python dependencies...
echo   This window will stay open when done.
echo ============================================
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo [ERROR] Install failed. Read the messages above.
  echo If Python is not found, install Python 3.11+ first
  echo and tick "Add python.exe to PATH" during setup.
) else (
  echo.
  echo [OK] Dependencies installed.
)
echo.
pause
