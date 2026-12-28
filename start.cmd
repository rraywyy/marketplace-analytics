@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" local_services.py
if errorlevel 1 (pause & exit /b 1)
start "" http://127.0.0.1:3300/dashboard/1
