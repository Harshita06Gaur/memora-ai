@echo off
setlocal
cd /d "%~dp0"
echo Starting MEMORA AI first-time setup...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_and_run.ps1"
if errorlevel 1 (
  echo.
  echo Setup did not finish. Read the message above.
  pause
)
