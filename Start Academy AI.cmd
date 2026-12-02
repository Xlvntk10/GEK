@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m scripts.local_study
if errorlevel 1 pause
