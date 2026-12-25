Silver Kitten v7.3.1 — top-edge movement fix
For the working v7.3 Colour Edition ONLY.
1. Exit the kitten completely.
2. Copy your existing SilverKitten v7.3 folder to a new folder, so
   the old version remains available.
3. Extract every file in this patch INTO the copied folder that contains
   Start_Pet.cmd, pet.py, art, head_art and coat_art.zip.
4. Allow replacement of matching files. Run Start_Pet.cmd.
5. Drag the kitten up near the top edge. Try pink, purple, blue and silver;
   the visible art should reach within 2 pixels of the working-area edge
   at the currently displayed pose. Transparent space can be off-screen.
   Taller poses are reclamped to keep visible pixels on screen.
If desktop mode is ON, gravity still drops a kitten released in midair.
For free placement, use desktop off BEFORE dragging. High window ledges
are accepted only if safe; they still need enough space for the sprite.
Speech bubbles may be above the screen when the kitten is at the top.
Move her down slightly to see them, or use the Talk window.
No new dependencies, no new animation files, no memory changes.
The root geometry uses a signed absolute Tk offset (+ followed by a
negative number) instead of right/bottom-relative offsets.
117 automated tests passed on the non-Windows development host, including
4,241 original frame-boundary checks and mock drag/drop tests.
Native Windows positioning, DPI and actual monitor behaviour still need
testing on your Galaxy Book4 Edge.
Reference: https://docs.python.org/3/library/tkinter.html#tkinter.Wm.wm_geometry
