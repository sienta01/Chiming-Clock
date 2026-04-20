@echo off
REM Launch the tray app detached and exit the batch immediately
start "" pythonw "%~dp0main.py"
exit /b 0