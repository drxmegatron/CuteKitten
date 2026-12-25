@echo off
setlocal
cd /d "%~dp0"
echo Close any running CuteKitten before updating.
pause
where git >nul 2>&1
if errorlevel 1 (
    echo Git is not installed or not in PATH. Install Git for Windows.
    pause
    exit /b 1
)
git pull --ff-only
if errorlevel 1 (
    echo Update failed. Your existing files and saved memory were not reset.
    echo Use Start_Pet.cmd to run your existing version offline.
    pause
    exit /b 1
)
call Start_Pet.cmd
exit /b
