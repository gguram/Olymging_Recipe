@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 tool\olymging.py & exit /b)
where pythonw >nul 2>nul && (start "" pythonw tool\olymging.py & exit /b)
chcp 65001 >nul
echo Python 3.10 or newer is needed: https://www.python.org/downloads/
echo (tick "Add python.exe to PATH" during install), then run this file again.
start "" https://www.python.org/downloads/
pause
