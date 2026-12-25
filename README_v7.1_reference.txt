SILVER KITTEN v7.1 — OPTIONAL DESKTOP PHYSICS EXPERIMENT
The v6.9 artwork, body clips, v6.4.3 head motion, behaviour, controls and
existing saved memory are preserved. No redesign, AI or new dependencies.

INSTALL: Close the existing pet completely. Extract this full ZIP to a NEW
folder (e.g. Documents\SilverKitten_v71), then double-click Start_Pet.cmd.
Python 3.11+ and Tkinter already used by v6.9 are sufficient.

TRY IT:
1. Restore a normal window (Notepad, for example). Make it wide enough
   for the kitten and position its top edge near, but above, the taskbar.
   Leave space above the window. Maximized windows are not suitable.
2. In the kitten's Talk box type: desktop on
3. Type: perch (or right-click > Jump to nearby window).
4. Move or close the window while the kitten sits on it.
5. Try: jump down / desktop status / explore off / desktop off
   You may also drag the kitten so its paws are near a window top edge
   and release. Explore on restores spontaneous platform exploration.
   Desktop awareness defaults OFF on a fresh profile and persists once set.
   Study and quiet mode prevent spontaneous platform exploration.

LIMITATIONS: experimental, primary monitor only; conservative window
geometry, distinct fixed-size pet with a maximum upward jump of 220 px;
no collision with individual UI controls or solid side walls. Window
position refreshes about every 400 ms. New trajectories use existing
jump frames; there may be visible posture changes at takeoff/landing.
Only simulated/mocked Windows geometry and Python tests were possible
in the development environment. Real Windows ARM64 overlay transparency,
DPI scaling, window detection, motion quality and power draw still need
testing on your laptop. No screen contents, window titles or keystrokes
are collected. No network or AI is required.

All previous Talk commands, focus mode, memory, local AI options and
controls are documented in README_v6.9_reference.txt.
