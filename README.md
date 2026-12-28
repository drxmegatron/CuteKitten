# CuteKitten — Silver Kitten v7.3.1

An offline interactive Windows desktop pet for the Samsung Galaxy Book4 Edge
(Snapdragon ARM64). Existing approved silver-blue kitten, pink/purple/blue coats,
head and pupil tracking, autonomous activities, desktop physics, games, study
mode, local memory and optional local AI. Includes the v7.3.1 top-edge fix.

## Set up once

1. Install Git for Windows if needed, and keep the existing Python 3.11+ with Tkinter.
2. In Command Prompt, run:

   ```bat
   cd /d "%USERPROFILE%"
   git clone https://github.com/drxmegatron/CuteKitten.git
   cd CuteKitten
   ```

3. Close any old kitten and double-click `Start_Pet.cmd`. The bundled artwork
   is automatically extracted and verified on the first run; no manual
   import or upload is required. Allow about 650 MB free disk space during
   first-time installation (the compressed parts remain in Git).
4. If you already cloned the previous source-only repository, simply double-click
   `Update_and_Run.cmd` to download all artwork once and automatically start.

## Future updates

Open `Update_and_Run.cmd` after closing the pet. It runs
`git pull --ff-only` then launches the pet. Use `Start_Pet.cmd` to run
offline without updating. Your local saved memory is not in Git.

All approved animation frames, coat colours and binary development references
are included in the tracked `assets/` archive parts. The launcher checks each
part and the unpacked artwork against the original hashes before installing.
The extracted `art/`, `head_art/`, `coat_art.zip` and development binary
references are ignored by Git to avoid duplicate copies. New source-only
updates do not download existing archive parts again.
The old optional Import_Assets.cmd is still available for existing installations.

## Controls and compatibility

Double-click the kitten or press F2 with the pet focused. The panel shows
Pet, Feed, Play, Talk, Sleep or Wake, and Explore. Select Autonomous to
resume roaming, Study to use the saved timer, or Quiet for quiet time.
Enable desktop awareness in Settings → Movement and exploration before
exploring windows. Icon discovery remains optional.

Settings also contains appearance, local AI and voice, manual actions,
performance options, Developer Testing Mode and Exit. Standard and Large
adjust panel controls for this session. The kitten retains its original
pixel dimensions. Escape goes back or hides the panel.

Right-click for commands, colours, talk, games and study mode. See README.txt,
README_v7.2_reference.txt and TOP_EDGE_FIX_README.txt for details.
Saved memory stays in `%LOCALAPPDATA%\MiniMegatron\memory.json`, outside Git.
No paid API, required cloud service or new Python runtime dependency.

Run `Check_Laptop.cmd` for a local check, or `python -m unittest discover`
for the automated suite after importing artwork. The v7.3.1 development suite
passed 117 tests on a non-Windows host; native Windows ARM64/Tk and visual
positioning still require laptop testing.

## Developer Testing Mode

See [Stage 22 release notes](STAGE_22.md) for installation, the rendering
profile, a standalone two-to-four-hour stability test and rollback.

Run the preview from the project directory:

```bat
python prepare_assets.py
python developer_preview.py
```

The preview opens in its own standard Windows window and can run alongside the
desktop pet. Every test starts with a fresh scene. **Jump** uses the desktop
physics to reach the test ledge. **Drop & Land** tests a fall and plays the
existing jump clip's landing frames at the point of contact. **Explore** runs
the autonomous route planner on the test scene until you select another test.
**Window Adventure** exercises Stage 16 with a simulated window, including the
normal rest period before the return leap. **Icon Adventure** exercises Stage 17
on three simulated desktop icons. The preview supplies the window and icon
geometry locally.
**Head Tracking** seats the kitten so you can move the pointer around it and
check the v6.4.3 head movement. **Climb**, **Window Adventure**, and **Live Rig**
require the existing Node renderer setup in `Setup_Live_Rig.cmd`.

FPS counts visible position or artwork updates per second, so it falls when the
kitten holds a pose. CPU is relative to one logical processor and RAM is the
Windows working set. Both readings cover the preview process. The preview
keeps its session data in memory.

## Stage 18 connected adventures

With the silver coat, roaming, desktop awareness, intelligent exploration,
autonomous exploration, climbing and icon stepping stones enabled, use
`explore now` or wait for an eligible trip. The planner checks up to five
outbound hops and their return arcs. When an icon supports the wall mount,
the kitten can climb directly from it, pull up, walk across the ledge and
leap back to the floor. Other routes can jump from an icon to a window top,
visit a nearby top, retrace the hops and approach a climb from the floor.
A climb needs a clear return corridor and enough energy. Existing
single-mode adventures remain available when a mixed route is unavailable.

In the preview, **Connected Adventure** uses a seeded two-icon wall transfer and
shortens the summit rest to three seconds. **Moving obstacle** moves the
window out of reach, **Interrupted climb** removes the wall during ascent,
and **Lost landing** removes a perch during a jump. The Node readout samples
the active rendering worker separately, using the same units as the preview.

## Stage 19 environment-aware play

Enable desktop awareness and live skeletal motion for the silver coat.
During free time on the floor, the kitten can investigate a nearby edge,
sniff, reach out, hide, or play. Icon investigation uses the existing opt-in
icon stepping stones. Cursor hunts require tracking and recent movement.
The Windows overlay lets pointer input pass through during a hunt and
restores normal interaction once the cursor clears the pet. Turning off
live motion stops new play routines.

The planner keeps six recent locations in memory for up to 145 seconds.
For hide-and-seek it uses an unobstructed side of a sufficiently tall
floor-level window and masks the covered part of the walking sprite.
Moving or removing that window ends the mask.

Use the bottom row of the developer preview to try each behavior.
**Cursor hunt** uses a stationary practice target when the pointer is
outside the scene. **Autonomous play** shortens the wait between decisions
and retains the normal personality and activity checks.

## Stage 20 daily life

The desktop pet chooses one follow-up at a time after an autonomous action.
It uses the existing emotion, hunger, energy and affection data alongside
recent activity, available room and familiar resting areas. It can walk
one complete stride to a better nap spot on the same surface. No extra
model, network access, or saved location history is required.

The last row in Developer Testing Mode offers six scenarios. Wake up
starts near the end of a nap. Play cycle uses a practice dot. Explore &
rest puts a window nearby as nap time approaches. Interrupt requests
petting during a seated pose. Daily life enables autonomous decisions,
live motion and exploration on the preview desktop.

24 h simulation runs the production motion scheduler at quarter-second
intervals in small batches with synthetic meals and focus periods. The
visible sleeping kitten runs in real time. The totals count clip starts,
including returns to idle. Reset cancels the simulation. This exercise
does not simulate Windows geometry or benchmark the rendering worker.

## Credits

See ASSET_CREDITS.txt, HEAD_ASSET_CREDITS_v6.4.3.txt and
OPENPETS_INSPIRATION.txt for attribution and reuse details. The original
art and application have no newly assigned public redistribution license.
