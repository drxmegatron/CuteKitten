SILVER KITTEN v6.9 — v6.8 BEHAVIOUR + ORIGINAL v6.4.3 HEAD MOTION

No new character design, hand-drawn or synthesized head sprites, or 3D
models. This integrates the existing v6.4.3 TWO-AXIS head-motion
controller and all 1,681 existing head sprites plus 13,448 gaze patches
into the working v6.8 desktop companion, preserving every v6.3 body
animation and gaze asset. Earlier ZIPs and app folders remain untouched.

Use Talk: 'sit front' then move the mouse above/below/around Ginger.
During attentive front-facing seated look/breathe phases, head yaw,
pitch and independent small eye movements use the v6.4.3 frames.
The scheduler continues seated grooming, washing, yawning and breathing.
During other postures or when stationary attention fades, the original
body sprites are displayed. Automatic sitting prefers the front view
with tracking on; manual sit side / sit three still use their original
animations. During transitions or interruption the head returns toward
neutral when time allows. Small visual changes can still occur between
v6.4.3's full-body head pose and the older seated art; there is no new
cross-fade or new interpolation. Head tracking is suppressed during
focus, quiet mode, drag and incompatible activities.
Use 'head off' to revert to v6.8 rendering and 'head on' to restore.
Try 'look up', 'look down', 'look left', 'look right', 'look at me'.
The fixed direction is held during eligible sitting phases for up to
ten seconds. The existing original horizontal/vertical tracking
limits and damped controller are unchanged. Each pose is loaded on
demand and shares the existing 30-frame and 36-eye-image caches.
See HEAD_ASSET_CREDITS_v6.4.3.txt.

INSTALL
1. Close the old kitten completely. Do not run both full pets together.
2. Extract this entire ZIP to a NEW folder such as Documents\SilverKitten_v69.
3. Open Start_Pet.cmd. Use the Python already installed on your laptop.
   Python 3.11+ with Tkinter is required; no pip installs needed.
4. Double-click the kitten for controls, right-click for the menu, or
   open Talk. Press Resume roaming if the previous saved preference
   had roaming disabled. Drag to reposition; click to pet.
5. If troubleshooting, run Check_Laptop.cmd. Native Windows ARM64
   window transparency, DPI, battery use and responsiveness need testing.
   This is standard Python/Tk source, not a native executable.

NEW TALK COMMANDS (work fully offline)
  play then groom then sit
  stretch then walk then sit
  stretch then sleep
  surprise me
  sit with me
  can you take a walk
  study 25
  focus 45
  set focus 25
  set break 5
  break
  cancel focus
  status
  remember I like microbiology
  memory
  help
The existing commands remain: walk, run, jump, sit, sit front, sit three,
sit side, groom, yawn, feed, pet, play, sleep, wake, stretch, chase,
resume, stop.

Plans: up to four distinct actions from walk, run, jump, play, stretch,
groom, yawn, sit, sleep. Sleep must be last and is a timed autonomous nap.
Manual actions interrupt a running plan. No movement story starts during
focus/quiet mode, or when roaming is off and the story includes travel.
Natural activity chains depend on energy, fullness, affection, hour,
activity cooldowns and allowed actions. Existing seated micro-actions
and sleep stirs remain. Cursor gaze disengages after several seconds
without motion; nearby moving cursor can cue a seated look at most once
per cooldown. No new head artwork or independently synthesized animation.

STUDY COMPANION
Start a focus timer of 1-90 minutes. While active, no spontaneous
roaming or play is started; sitting and napping are allowed. Manual
pet/feed/rest interactions still work. The timer and break remaining
time appear above the kitten. Completing focus records the full
session count and minutes, rewards affection, and starts the configured
break countdown (1-30 minutes; default 5). It does not auto-start the
next focus session. Starting a break early or cancelling a timer
does not count that focus session. Timers stop when the application exits.

OPTIONAL LOCAL AI (not required)
The offline brain remains the default if AI was previously off. If you
already have Ollama with a compatible model installed, type:
  model llama3.2:3b
  ai on
  AI choose activity
  ai off
Use the exact model name installed locally; test a smaller local model
if desired. The app does not download models or install Ollama. It uses
only the existing loopback URL http://127.0.0.1:11434, blocks redirects
and proxies, checks the selected model is available, and unloads it
after a reply. It sends owner, saved notes and recent chat to the local
server, so avoid sensitive or patient-identifying information. Ordinary
chat is conversational only. Only the explicit 'AI choose activity'
command asks the model for an animation plan. The result is strictly
validated against existing actions, blocked in focus/quiet mode, and
discarded if a newer interaction happens during the AI request. Invalid
results fall back to a deterministic offline suggestion. A local model
cannot generate new animation or execute commands outside the pet.
No live Ollama instance or laptop NPU/GPU was tested here.

MEMORY
Shared path: %LOCALAPPDATA%\MiniMegatron\memory.json
Existing notes, name, counters and preferences are preserved. On first
launch v6.8 creates before-silver-v68.json when old memory exists.
The earlier one-time backup is retained. The new focus-minute and
AI-model settings are additional fields. Older versions may drop these
new fields if run and saved; keep a copy of the current memory before
switching back. Do not run multiple pet versions at once.
The head_tracking setting is saved in the shared memory. Old versions may discard this new setting.

TESTS: run python -m unittest discover in this folder.
See TEST_RESULTS.txt and ASSET_CREDITS.txt. The old v6.3 README is
included for reference; the new README takes precedence.
