@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -c "import tkinter; import sys; assert sys.version_info >= (3,11)" >nul 2>&1
  if not errorlevel 1 (
    py -3 prepare_assets.py
    if errorlevel 1 (
      pause
      exit /b 1
    )
    py -3 pet.py
    if errorlevel 1 pause
    exit /b
  )
)
where python >nul 2>&1
if not errorlevel 1 (
  python -c "import tkinter; import sys; assert sys.version_info >= (3,11)" >nul 2>&1
  if not errorlevel 1 (
    python prepare_assets.py
    if errorlevel 1 (
      pause
      exit /b 1
    )
    python pet.py
    if errorlevel 1 pause
    exit /b
  )
)
echo Python 3.11+ with Tkinter is required. See README.txt.
pause
