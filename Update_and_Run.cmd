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
if not exist "art\manifest.json" goto missing
if not exist "head_art\gaze.json" goto missing
if not exist "coat_art.zip" goto missing
call Start_Pet.cmd
exit /b
:missing
echo Artwork missing. Run Import_Assets.cmd once, then Start_Pet.cmd.
pause
exit /b 1
