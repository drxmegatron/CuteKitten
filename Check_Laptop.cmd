@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -c "import tkinter; import sys; assert sys.version_info >= (3,11)" >nul 2>&1
  if not errorlevel 1 (
    py -3 support.py
    pause
    exit /b
  )
)
where python >nul 2>&1
if not errorlevel 1 (
  python -c "import tkinter; import sys; assert sys.version_info >= (3,11)" >nul 2>&1
  if not errorlevel 1 (
    python support.py
    pause
    exit /b
  )
)
echo Python 3.11+ with Tkinter is required. See README.txt.
pause
