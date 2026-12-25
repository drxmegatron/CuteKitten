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

3. Double-click `Import_Assets.cmd` and enter the path to the **existing extracted
   SilverKitten v7.3 or v7.3.1 folder**, containing `art`, `head_art` and
   `coat_art.zip`. The script checks all three against the approved asset
   fingerprints, copies once, and refuses to overwrite mismatching files.
   If you no longer have that folder, extract the original full v7.3 Colour
   Windows ZIP first. The small top-edge patch alone does not contain art.
4. Close any old kitten and run `Start_Pet.cmd`.

## Future updates

Open `%USERPROFILE%\CuteKitten\Update_and_Run.cmd` after closing the pet.
It runs `git pull --ff-only` then launches the pet. Use `Start_Pet.cmd` to
run offline without updating. Never delete the artwork when updating.

The repository currently tracks the application source, tests, documentation and
asset fingerprints. The 20,916 existing art files and coat archive are imported
locally once, not transferred through the source repository. Updates that add
new artwork may need a separate asset transfer until the artwork is committed.
If you want Git to host the full runtime artwork as well, run the optional
`Publish_Artwork.cmd` once after import. It verifies the files and asks for
confirmation before adding and pushing the artwork to the public repository.
Git may require sign-in and a configured commit author; the upload is about 213 MB.
After that, fresh clones include the runtime artwork automatically.
Optional binary development references (tools/kitten.png and tools/vuena_cat.glb)
are also not bundled; the original package contains them.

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
