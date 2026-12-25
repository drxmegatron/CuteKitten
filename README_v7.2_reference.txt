SILVER KITTEN v7.2 — PLAYTIME & SMOOTHER MOVEMENT
Built from v7.1. All approved kitten body art and the exact v6.4.3 head
and gaze frames are unchanged. No Electron, AI, API, or pip dependencies.

INSTALL
Close your previous kitten, extract the complete ZIP to a NEW folder
(e.g. Documents\SilverKitten_v72), open SilverKitten, run Start_Pet.cmd.
Python 3.11+ with Tkinter as in v7.1 is enough. Existing local memory is
used automatically. Do not run two versions at the same time.

TRY THESE TALK COMMANDS
 ball (or fetch)    — rolling interactive ball game (not mouth pickup).
                       Click the ball to nudge it while it rolls.
                       Kitten approaches, makes a playful hop, nudges
                       the ball, repeats, then grooms and sits.
 stop ball          — end the game.
 toy off / toy on   — disable/enable autonomous ball play (default on).
 smooth off / smooth on — select old discrete or smoother travelling
                       positions (default on). Artwork FPS unchanged.
 desktop on        — optional v7.1 window-ledge physics.
 perch / jump down / desktop off — existing platform commands.
 throw on / throw off — opt-in bounded drag release momentum, only
                       when desktop mode is on. Default off. Drag slowly
                       and release for a normal drop; quick drag for a
                       gentle glide/fall. No elastic kitten bouncing.

Autonomous toy play has an initial 95-second wait and 110-second minimum
cooldown, requires an idle eligible pet, roaming enabled, enough energy
and food, and a floor or suitable wide ledge. It will stop when you
interact, give another action, start focus, or the platform disappears.
Quiet/study mode suppresses play. A ball counts only after the kitten
reaches its contact zone. No source art depicting carrying/fetching was
invented. The motion may still look like a hop near a ball, not a
precisely animated paw strike. The frame-based original gaze remains.

Motion moves between existing travel frames using fractional positions,
up to 60 position ticks per second; stationary playback remains at the
original clip-specific timing. Cursor chase uses bounded acceleration;
desktop-mode chase is restricted to the supporting platform. Ledge
tracking checks more often when supported on a window (about 160 ms).
Only original frame timing and geometry, not newly generated body frames.

Windows ARM64: standard Python/Tkinter and pointer-size-correct ctypes.
103 Python tests passed in a non-Windows environment, including 120
simulated toy rounds. Native Windows transparency, toy window input,
high-DPI placement, responsiveness, battery and visual quality still
require actual testing on the Galaxy Book4 Edge. The preview is a
simulated desktop, not a Windows recording. The original v7.1 package and
v6.9 are untouched. Existing controls and memory remain compatible.

See README_v7.1_reference.txt and README_v6.9_reference.txt for prior
commands. See OPENPETS_INSPIRATION.txt for source provenance.
