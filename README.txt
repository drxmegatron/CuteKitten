SILVER KITTEN v7.3 — CHANGEABLE COATS
Four options: original silver-blue, lavender purple, rose pink, sky blue.
Same existing body art, animations, head turns, gaze and game logic.

INSTALL: Exit the current kitten. Extract the complete ZIP into a NEW
folder and open Start_Pet.cmd from SilverKitten. Or use the separate
v7.2 upgrade ZIP in a copy of your existing v7.2 folder. Keep the file
coat_art.zip beside pet.py. Do NOT extract coat_art.zip itself.

HOW TO CHANGE COLOURS
Right-click the kitten > Coat colour > choose a colour.
Or use the Talk box:
  color purple
  color pink
  color blue
  color silver
The selected coat is saved in the existing local memory. You can switch
while playing, walking, sleeping or sitting; the Talk command does not
reset the ongoing animation. Original silver uses the original PNGs.

TECHNICAL NOTE: the colour pack contains one common indexed image for
each original frame/eye patch, and three shared palette tables. The
runtime inserts a small colour palette into each PNG when loading it.
No Pillow, NumPy, AI model, cloud, paid service or new runtime installation
is needed. Indexed variants may show slight differences in shading from
the true-colour original. All original art remains byte-identical, and
the colour pack was verified to preserve the original alpha masks.
The optional offline rebuild script is tools/build_coats.py (Pillow and
NumPy required only to regenerate the data pack, not to run the pet).

Previous features and commands: README_v7.2_reference.txt,
README_v7.1_reference.txt and README_v6.9_reference.txt.
109 Python tests passed. Windows ARM64 / Tk PNG loading, performance
and visual appearance on the Galaxy Book4 Edge must still be checked.
Run Check_Laptop.cmd to test sample colour PNGs on your laptop.
