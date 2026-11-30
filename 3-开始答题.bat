@echo off
chcp 65001 >nul
title Start answering
cd /d "%~dp0"
python auto_exercise.py
echo.
echo (Done. Submitted questions are skipped automatically next time.)
pause
