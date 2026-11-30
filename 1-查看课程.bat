@echo off
chcp 65001 >nul
title List courses
cd /d "%~dp0"
python auto_exercise.py --list
echo.
echo (Copy the course number into config.py: COURSE_INDEX = 0 / 1 / 2 ...)
pause
