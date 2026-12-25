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

Right-click for commands, colours, talk, games and study mode. See README.txt,
README_v7.2_reference.txt and TOP_EDGE_FIX_README.txt for details.
Saved memory stays in `%LOCALAPPDATA%\MiniMegatron\memory.json`, outside Git.
No paid API, required cloud service or new Python runtime dependency.

Run `Check_Laptop.cmd` for a local check, or `python -m unittest discover`
for the automated suite after importing artwork. The v7.3.1 development suite
passed 117 tests on a non-Windows host; native Windows ARM64/Tk and visual
positioning still require laptop testing.

## Credits

See ASSET_CREDITS.txt, HEAD_ASSET_CREDITS_v6.4.3.txt and
OPENPETS_INSPIRATION.txt for attribution and reuse details. The original
art and application have no newly assigned public redistribution license.
