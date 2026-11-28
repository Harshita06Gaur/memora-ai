@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First-time setup is required. Double-click setup_and_run.bat.
  pause
  exit /b 1
)
if not exist ".env" (
  echo API configuration is missing. Double-click setup_and_run.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 pause
