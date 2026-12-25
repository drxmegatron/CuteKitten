@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 asset_import.py %*
    pause
    exit /b
)
python asset_import.py %*
pause
