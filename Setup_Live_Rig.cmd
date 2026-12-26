@echo off
cd /d "%~dp0"
where node >nul 2>&1
if errorlevel 1 (
  echo Install Node.js 22 LTS or newer for your Windows architecture first.
  pause
  exit /b 1
)
where npm >nul 2>&1
if errorlevel 1 (
  echo npm is required to install the optional renderer.
  pause
  exit /b 1
)
if not exist "tools\kitten.png" (
  echo Missing original artwork. Run Start_Pet.cmd once to install bundled art.
  pause
  exit /b 1
)
call npm install --prefix tools --no-save --no-package-lock @napi-rs/canvas@0.1.100
if errorlevel 1 (
  echo Optional renderer installation failed. Normal and cached modes still work.
  pause
  exit /b 1
)
node tools\live_rig_worker.cjs <nul
if errorlevel 1 (
  echo Live renderer could not start on this computer. Normal and cached modes still work.
  pause
  exit /b 1
)
echo Live skeletal renderer ready. Start Cute Kitten and choose Try live skeletal routine.
pause
