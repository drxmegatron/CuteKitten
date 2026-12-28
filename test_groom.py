import tkinter as tk
import unittest
from developer_preview import PreviewState
from pet import Pet
from coats import CoatPack, STYLES
from motion import CLIPS


class GroomCache(unittest.TestCase):
    def test_cached_and_mirrored_patches(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        p = Pet.__new__(Pet)
        p.root, p.state, p.coats, p.groom_pack = root, PreviewState(), CoatPack(), None
        self.addCleanup(p.coats.close)
        self.addCleanup(lambda: p.groom_pack and p.groom_pack.close())
        self.addCleanup(p.image.cache_clear)
        for style in STYLES:
            p.state.data['coat'] = style
            p.image.cache_clear()
            for name, clip in CLIPS.items():
                if name != 'groom' and not name.endswith(('_groom', '_wash')):
                    continue
                for i in range(clip['n']):
                    t = i / clip['fps'] / clip['len']
                    active = .19 < t < .79 if name == 'groom' else .06 < t < .94
                    photo = p.image(name, i, 1)
                    key = f'{style}-{name}-{i}.png'
                    self.assertEqual(key in p.groom_pack.namelist(), active, key)
                    if active and i == clip['n']//2:
                        self.assertIs(photo, p.image(name, i, 1))
                        patch = tk.PhotoImage(master=root, data=p.groom_pack.read(key), format='png')
                        mirror = p.image(name, i, -1)
                        for x in range(10, 110, 4):
                            for y in range(30, 110, 4):
                                self.assertEqual(photo.get(136+x, 124+y), patch.get(x, y))
                                self.assertEqual(mirror.get(167-x, 124+y), patch.get(x, y))
