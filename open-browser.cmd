@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.ps1 first to install this project's dependencies.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" launch.py --open-only
if errorlevel 1 pause
