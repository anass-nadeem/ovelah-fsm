@echo off
setlocal
set "PYTHONPATH=%~dp0..\.ovelah-dev\.venv\qa;%PYTHONPATH%"
cd /d "%~dp0backend"
"%~dp0..\.phase2\.venv\Scripts\python.exe" tests\browser_staff.py --interactive
if errorlevel 1 pause
