import random
import unittest

from developer_preview import (
    ADVENTURE_WINDOW, START_X, WORK, PreviewGeometry, PreviewIcons, PreviewState,
)
from desktop_world import World
from icon_explore import plan as plan_icons
from intelligent_explore import choose_window_climb


class PreviewSceneTests(unittest.TestCase):
    def test_window_adventure_has_safe_ascent_and_return(self):
        data = PreviewState().data
        geometry = PreviewGeometry()
        geometry.rects = (ADVENTURE_WINDOW,)
        world = World(WORK, START_X, WORK[3])
        world.sync(WORK, geometry.scan(0, WORK), 0)
        choice = choose_window_climb(world, geometry.rects, data, random.Random(1))
        self.assertIsNotNone(choice)
        self.assertEqual(choice[1], ADVENTURE_WINDOW)

    def test_icon_adventure_has_three_reversible_hops(self):
        data = PreviewState().data
        geometry = PreviewGeometry()
        icons = PreviewIcons()
        world = World(WORK, 261, WORK[3])
        ledges = geometry.scan(0, WORK)
        self.assertEqual(icons.scan(0, WORK, geometry.rects, enabled=False), [])
        world.sync(WORK, ledges + icons.scan(0, WORK, geometry.rects, enabled=True), 0)
        choice = plan_icons(world, geometry.rects, data, random.Random(1))
        self.assertIsNotNone(choice)
        self.assertEqual(len(choice[2]), 3)
