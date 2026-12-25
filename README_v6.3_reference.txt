SILVER KITTEN  /  Desktop companion 6.3
For Samsung Galaxy Book4 Edge, Windows ARM64

START HERE
1. Right-click the old pet and exit it. If it starts automatically, remove
   only its old shortcut from shell:startup. Leave its files in place.
2. In File Explorer choose Extract All. Pick a new local folder such as
   %USERPROFILE%\Documents\KittenV62. Open SilverKitten inside it.
   Keep art and the Python files together. Do not start inside the ZIP.
3. Double-click Start_Pet.cmd. Your existing Python 3.11 or newer with
   Tk is all the app needs. No pip, administrator rights or API key.
   The console will print which Python architecture was selected.
4. Find the kitten above the primary taskbar. Drag to move. Click to pet.
   Use the Silver Kitten 6.3 window for actions. Exit closes the pet.
   Hide keeps it running. Double-click the kitten to restore the controls.
5. Later you can use Start_Quietly.pyw without a console if Windows has
   associated .pyw files with Python. For optional launch at sign-in,
   create a shortcut to it and copy that shortcut into shell:startup.

CHECK THE UPDATE
* Start_Pet.cmd opens a separate control window. With roaming on, quiet
  mode off and enough energy, a first walk starts after about two seconds.
* Press Resume roaming if the kitten stays still. It starts a walk now,
  wakes the kitten, turns on roaming and clears Quiet and any focus timer.
  These roaming preferences are saved. Notes and counters are kept.
* Click Feed, Play and Walk in the window to test each action.
* Open Talk and type one command per message. Supported commands include
  walk, feed, pet, play, stretch, sleep, wake, chase, stop, resume,
  run, jump, sit, groom, yawn, sit front, sit three, sit side or face me.
  Stop pauses walks. Resume has the same effect as Resume roaming.
  These work without a model. Commands are handled before chat replies.
* The controls show the current action and any animation error. Errors
  are also logged locally to %LOCALAPPDATA%\MiniMegatron\SilverKitten-errors.log.
  If needed, report the error line only. Do not send memory.json.
* If the older kitten will not exit via right-click, close its launcher
  console or restart Windows before starting 6.3. Do not run both versions.

QUICK LAPTOP CHECK
Check_Laptop.cmd prints Python type and Tk version, checks the frame files,
tests PNG decoding and mirroring and tries the Windows transparency setting.
It doesn't read your memory. ARM64 means native Python. x64 means your
existing Python is an x64 build. If the app works, you can keep using it.
If the launcher fails, use the console window for details. You can also
open a terminal in this folder and run py -3 pet.py or python pet.py.
For missing Tk, test the same interpreter with py -3 -m tkinter.
Official Windows installers if needed: https://www.python.org/downloads/windows/

Try dragging, right-clicking, Take a walk, Play with butterfly and Sleep.
During sleep, click to wake and receive a cuddle. Try quiet mode while
typing. On your screen please check edge transparency, any visible colour
fringe, primary taskbar alignment and responsiveness at your usual display
scale. Use Task Manager to check CPU, memory and battery impact during an
idle period and while playing. No measurements on a Snapdragon are claimed.

NEW IN VERSION 6.3 — Living postures
* During a seated hold, Ginger now runs a nested sequence of breathing,
  blinks, ear/tail motion, head tilt, paw grooming, face washing and yawning.
  The hips and support paw stay planted. Front, three-quarter and profile
  views share these actions. Idle breaths and look-around retain gaze patches.
* Try "sit front", then wait 20–30 seconds without giving commands. "Groom"
  or "yawn" during an established sit now returns to the same seated pose.
  Travel, petting and feeding can interrupt the sequence.
* Quiet/study seated activity is limited to breathing and occasional looking.
  During naps she may briefly stir, twitch her ears or peek before settling.
* Existing movement art, memory location and controls have not changed.
  No AI, internet, additional Python packages or runtime rig engine is needed.
* The prototype uses baked 2D joint animation and short shared endpoint
  segments. It does not independently animate every possible limb or full
  head angle; scratching and paw twitches while sleeping remain future work.

NEW IN VERSION 6.2 — Visual awareness
* Sit now cycles between front, three-quarter and profile head views while
  retaining the approved side-view seated body. Try face me or sit front,
  sit three, or sit side in Talk to choose one immediately.
* Sleep uses the original front face with closed eyes, soft breathing and
  head resting on the paws. Bed and wake turn the head during the transition.
* The neutral head pitch is lowered during idle and sitting. Small head
  nods and inner ear motion are adapted from Vuena's CC0 animation curves.
* Eye tracking is on by default. While idle or in a seated hold, Ginger
  follows the pointer using separately composited eye patches. The gaze
  controller eases and quantizes horizontal and vertical movement into
  nine directions. It does not change the window position or use AI.
* Right-click and toggle Eye tracking to disable it. Tracking automatically
  rests during sleep, focus, quiet mode, dragging, and active movements.
* Rollover removed from runtime art, commands, menu and autonomous choices.
* Existing walk/run/jump/groom/yawn/play/pet/feed/stretch frames unchanged.
* The three-quarter pose is a 2D foreshortening approximation, not an actual
  perspective-rendered 3D head. No paid assets or new runtime packages.

BEHAVIOUR IMPROVEMENTS RETAINED FROM VERSION 6.1
* The previous forced walking timer is gone after the welcome walk.
* Sitting lasts roughly 29–43 seconds; v6.3 uses nested seated actions.
* Naps usually begin within several minutes, sooner if energy is low.
  Automatic naps run about 95–135 seconds including settling down.
  Manual sleep continues until you wake or interact with the kitten.
* Cooldowns, time-share balancing, and overdue-activity priority encourage
  grooming, play, runs, jumps, yawns and stretching.
* A spontaneous nap can lead to wake, yawn, stretch and groom. Interactions
  cancel the remaining sequence. A seated kitten retraces its pose to
  standing before responding (normally about a second).
* Focus/study: no autonomous travel, play or snack messages. The kitten can
  sit for up to 90 seconds at a time or nap. Manual non-travel actions
  remain available. Quiet mode suppresses new main activities; gentle seated movements continue.
* BEHAVIOUR_TEST.txt records the historical v6.1 comparisons with version 6.0.
  No new runtime dependencies.

VERSION 6 ACTIONS
* Run: acceleration and deceleration with a separate four-paw gait.
* Jump: crouch, takeoff, airborne pose and landing with forward travel.
* Sit: lower the hindquarters, fold the hind legs, then rise.
* Groom: sit, lift the front paw, lick and lower the paw.
* Yawn: close the eyes, tilt the head, open the mouth and recover.
* All five are available in the controls and Talk, and may occur autonomously.
  Autonomous seated poses retrace before a new action starts; the newest
  queued request wins. Other manual gestures can finish their brief clip. Run and jump can be stopped immediately by focus or drag.

CONTROLS
* Click for affection. Click and drag to move the whole pet.
* Feed serves a bowl. Play triggers a pounce. Stretch returns to standing.
* Sleep includes the reviewed stretch and tuck. Manual sleep holds until
  you wake the kitten. Automatic naps end on their own.
* Take a walk moves toward the side with more room. Chase cursor follows
  the pointer for eight seconds. Use Return to taskbar to reset placement.
* Roaming controls automatic walks. Quiet mode stops new main activities and ordinary
  bubbles. Chat can stay open while the kitten walks. Already-started
  animations other than walks can finish. Manual Walk and Chase work even
  with roaming disabled, except during a focus session.
* Study together runs a 25-minute countdown and suspends roaming and
  active choices, with sitting and napping allowed. A completed session earns affection and increments
  the saved count. The countdown is in memory only and stops on exit.
* The mood model uses energy, fullness, affection and time of day. It can
  choose to play, stretch, nap, walk, run, jump, sit, groom, yawn,
  ask for food or idle. It simulates
  emotions. The app does not read your desktop contents.

MEMORY
This edition keeps the existing Ginger project name and shared data path
%LOCALAPPDATA%\MiniMegatron\memory.json. Settings, notes and counters are
shared with Ginger, so use only one edition at a time. Before first use,
an existing memory.json is copied to before-silver-v5.json in the same
folder. This is a one-time backup. To roll back, exit both pets, keep a
copy of your current memory.json and restore that backup as memory.json.
Reset saved memory asks for confirmation. The backup remains on disk.
Files are plain text. Avoid patient details, passwords and sensitive notes.

TALK / MEMORY
Try "call me Mo", "remember tea at 5", "memory" and "how are you?".
By default replies are scripted. Up to 20 notes are retained, 240 characters
each. AI is optional. Local AI uses the old preference if saved. When on,
questions, notes, owner and up to 8 recent chat messages are sent only to
the local Ollama endpoint at 127.0.0.1:11434. It expects an existing local
llama3.2:3b installation and local-only server. No model is downloaded by
the pet. If you have no local model, leave Local AI off. Replies from a
live model and hardware acceleration have not been tested. No API key.
Chat history is kept in RAM for this session. The pet runs without Wi-Fi.

IMPLEMENTATION AND LIMITS
The primary desktop uses Tk on Windows with keyed transparency, binary
alpha edges, and a 304 by 240 sprite area. The caption area above it is
transparent when not in use. The app does not replace wallpaper. Turn off
Always on top if you want normal windows to cover it.
The overlay uses a 30-frame cache. Animation timing follows elapsed time
and can skip frames under load. Clips range from 6 fps in sleep to 30 fps
in motion. Full-screen games, secondary displays and Windows scaling need
local checks. This is Python source, with no prebuilt executable.
Developer checks: python -m unittest -v. GUI unit tests simulate Tk.
The art folder contains complete runtime PNGs. Optional animation sources
are in tools. Only rebuilding the sprites needs Node and @napi-rs/canvas
0.1.100. From the SilverKitten folder run node tools/bake.cjs to regenerate old
frames; node tools/bake_new.cjs for the five newer movement clips; then
node tools/bake_awareness.cjs to regenerate the head variants and gaze patches.
894 existing v6.1 movement frames are byte-identical in the shipped edition.
All runtime files can be used as shipped, without Node.

CREDITS
Kitten drawn from your silver-blue turnaround sheet.
Walk and run joint timing adapted from Orange Tabby by vinish.dev
https://vinish.dev/free-3d-models/cats
https://vinish-models.pages.dev/cats/orange-tabby.glb
CC BY 4.0 https://creativecommons.org/licenses/by/4.0/
Joint data projected to a side view, interpolated, retimed and fitted to
the original 2D rig with paw planting. Keep attribution on reuse.

See ASSET_CREDITS.txt for the reuse audit and CC0/CC BY source details.
