@echo off
cd /d "%~dp0"
python stability.py --hours 2
if errorlevel 1 (
  echo Test stopped early or a diagnostic needs review.
  pause
)
