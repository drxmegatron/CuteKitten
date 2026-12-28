# Stage 22 release candidate

This is a development build on `developer-testing`. No release or migration
is required. The desktop app and its Stage 21 panel retain the existing
settings and commands. The testing tools use a separate in-memory pet.

## Changes

- Live play and climbing send a bounded binary PNG and frame metadata through
  the existing local pipe. Transparent margins are restored in the original
  sprite coordinates. The full PNG path remains available for comparison.
- Tk reuses two cleared image buffers. The scheduler waits for the requested
  pose time and keeps one render in flight. The idle eye cache now fits a
  full loop. Long taskbar naps reduce window queries. Raised supports,
  work area changes and waking restore normal checks.
- The developer preview initializes scene flags before the first animation
  callback. Missing preview or rendering prerequisites give setup guidance.
- Windows regression automation covers Python and Node on pushes and pull
  requests targeting `developer-testing`.

## Installation and local checks

Use a fresh directory so a previous installation and any local edits stay intact.
Install Git, Python 3.11 or later with Tk, and Node.js 22 or later with npm
for live motion. Use Windows ARM64 Node on Snapdragon. An x64 Python with
Tk also works under Windows emulation. Run in PowerShell.

```powershell
git clone --branch developer-testing https://github.com/drxmegatron/CuteKitten.git C:\CuteKitten-Stage22
Set-Location C:\CuteKitten-Stage22
python prepare_assets.py
.\Setup_Live_Rig.cmd
python developer_preview.py
```

Close the preview before running benchmarks. If the renderer setup fails,
confirm `node -p process.arch`, Node version and the canvas installation
in `tools`. The original sprite animations work without Node. The cached
motion pack, local AI and voice remain optional. No model installation is
part of this update.

To use the regular pet, exit any running pet first and run `Start_Pet.cmd`.
Only the regular app uses the existing saved state. For isolated testing,
stay in the preview and diagnostic tools.

```powershell
$env:LIVE_RIG_REQUIRED = "1"
python -m unittest discover
$tests = (Get-ChildItem tools/test_*.cjs).FullName
node --test @tests
python profile_render.py
python stability.py --review
```

The fixed play profile reports displayed skeletal frames, 95th percentile
frame interval, mean Tk paint time, Python process CPU and sampled worker
CPU and working sets. CPU is relative to one logical processor. Compare
repeated runs with the same power mode, scaling and background workload.
The short review lasts about four minutes and covers walking, running,
takeoff, landing, climbing, ledges, icons, play, grooming, rest, waking
and interruptions.

## Independent Windows stability run

Double-click `Stability_Test.cmd` for two hours or run
`python stability.py --hours 4` for four. Three hours is also supported.
Keep the PC awake and the session signed in. No Codex connection is
needed. The normal preview window cycles through long autonomous sessions
and shorter deterministic tests with synthetic windows, icons and a fixed
pointer. Avoid manual scene changes during this run. Closing the window
ends it early.

Each run creates a unique JSON Lines file under
`%LOCALAPPDATA%\CuteKittenDiagnostics`. Samples every two seconds include
elapsed time, scene and clip, FPS, process CPU, working sets in MiB,
worker status, exception counts and warning flags. Errors log class names
only. No screenshots, window titles, pointer paths, typed text, speech or
pet memory are recorded. No logs are uploaded.

Look for a final `complete` row, zero exceptions and remaining workers,
and `review_needed` set to false. Exit code 1 means interruption or review
required. Missing samples or a missing final row warrant investigation.
The monitor flags unchanged visuals after 30 seconds, growth above 64 MiB
relative to the first sample in a scene and previously seen child processes
still running five seconds after detachment. These heuristics can flag a
quiet pose or cache warmup. They cannot diagnose all leaks or detect a
permanently blocked UI thread from within that thread.

## Release checks and rollback

Before approval, review the Windows Actions run, a completed long diagnostic,
and actual desktop behaviour with moved or closed windows, sleep and resume,
and multiple DPI settings. Test ordinary clicks and typing around the pet.
The test scene does not certify system suspend, device battery life or
interaction with arbitrary third-party windows.

For rollback, exit the pet and preview. Reopen your previous installation
or use a separate checkout of Stage 21. Run from the Stage 22 repository.

```powershell
git worktree add --detach C:\CuteKitten-Stage21 78f77e6ff874d09401a9a580adad182c1fe2a246
Set-Location C:\CuteKitten-Stage21
python prepare_assets.py
.\Setup_Live_Rig.cmd
.\Start_Pet.cmd
```

Use an unused destination. No reset, force push, memory deletion or
branch change in the original checkout is needed. Do not run both desktop
pets simultaneously.
