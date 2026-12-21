@echo off
chcp 65001 >nul
title Olymging Recipe - E-M1 Mark II
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
where py >nul 2>nul && (py -3 -u tool\olymging.py %* & goto done)
where python >nul 2>nul && (python -u tool\olymging.py %* & goto done)
echo Python 3.10 or newer is needed: https://www.python.org/downloads/
echo (tick "Add python.exe to PATH" during install), then run this file again.
start "" https://www.python.org/downloads/
:done
echo.
pause
