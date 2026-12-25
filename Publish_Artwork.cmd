@echo off
setlocal
cd /d "%~dp0"
echo This OPTIONAL one-time operation uploads the approved artwork to your PUBLIC CuteKitten repository.
echo It uploads about 213 MB. It does not upload saved memory or conversation history.
choice /C YN /M "Publish the artwork to GitHub"
if errorlevel 2 exit /b
where git >nul 2>&1
if errorlevel 1 goto fail
git diff --quiet
if errorlevel 1 goto fail
git diff --cached --quiet
if errorlevel 1 goto fail
git pull --ff-only
if errorlevel 1 goto fail
where py >nul 2>&1
if errorlevel 1 (
    python asset_import.py "%CD%"
) else (
    py -3 asset_import.py "%CD%"
)
if errorlevel 1 goto fail
if not exist "art\manifest.json" goto fail
if not exist "head_art\gaze.json" goto fail
if not exist "coat_art.zip" goto fail
git add -f -- art head_art coat_art.zip
if errorlevel 1 goto fail
git diff --cached --quiet
if errorlevel 1 (
    git commit -m "Add approved v7.3.1 kitten artwork"
    if errorlevel 1 goto fail
)
git push
if errorlevel 1 goto fail
echo Artwork published successfully.
pause
exit /b 0
:fail
echo Publishing did not complete. Review the Git error above. Your local artwork and memory are unchanged.
pause
exit /b 1
