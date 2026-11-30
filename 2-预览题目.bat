@echo off
chcp 65001 >nul
title Preview questions (no submit)
cd /d "%~dp0"
python auto_exercise.py --preview
echo.
echo (Preview only. Nothing was submitted.)
pause
