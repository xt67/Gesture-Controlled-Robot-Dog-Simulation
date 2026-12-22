@echo off
REM #dev/creator=tubakhxn
setlocal EnableExtensions
cd /d "%~dp0"
title Go1 Gesture Control
echo ==== Go1 Gesture Control - launcher ====

set "PY="
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if defined PY goto havepy
where python >nul 2>nul
if %errorlevel%==0 (
  python -c "import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
:havepy
if not defined PY (
  echo [ERROR] Python 3.9 or newer was not found.
  echo Install it from https://www.python.org/downloads/  ^(tick "Add python.exe to PATH"^) and run START.bat again.
  pause
  exit /b 1
)
echo Using: %PY%

echo Checking existing installation (only missing packages / model files are installed)...
%PY% setup_check.py --install
if errorlevel 1 (
  echo.
  echo Setup failed - see the messages above.
  pause
  exit /b 1
)

echo Launching Go1 Gesture Control...
%PY% main.py %*
if errorlevel 1 (
  echo.
  echo The app exited with an error - see the messages above.
  pause
)
endlocal
