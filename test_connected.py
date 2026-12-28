import random
import unittest
from unittest.mock import patch

import test_controls
from connected import ConnectedTrip
from desktop_world import World, WindowRect, IconPerch
from developer_preview import WORK, STONES, TOWER, WALL, MOUNT_STONES, PreviewGeometry, PreviewIcons
from motion import Motion


class ConnectedTests(unittest.TestCase):
    stub = test_controls.ControlChecks.stub

    def setUp(self):
        test_controls.ControlChecks.setUp(self)
        p = self.obj
        p.x0, p.y0, p.x1, p.y1 = WORK
        p.windows = PreviewGeometry()
        p.windows.rects = (TOWER,)
        p.icons = PreviewIcons()
        p.icons.raw = STONES
        p.state.data.update(energy=100, fullness=100, toy_auto=False, edge_climb=True,
                            icon_explore=True, desktop_awareness=True)
        p.world = World(WORK, 261, 644)
        self.now = p.motion.start
        p.motion = Motion(self.now, random.Random(18))
        p.motion.first = False
        p.icon_due = p.climb.window_due = 0
        p.world.sync(WORK, p.desktop_platforms(self.now), self.now)

    def advance(self, until):
        p = self.obj
        with patch("pet.time.monotonic", side_effect=lambda: self.now):
            for _ in range(900):
                self.now += 1/30
                p.step()
                if until(p):
                    return
        self.fail((p.route, p.world.support, p.motion.clip, p.problem, p.state.data["energy"]))

    def test_round_trip_continues_to_climb(self):
        self.advance(lambda p: p.world.support and p.world.support.id == TOWER.id)
        self.advance(lambda p: p.climb.active)
        self.assertTrue(self.obj.climb.active.autonomous)
        self.assertEqual(self.obj.climb.active.style, "ledge")

    def elevated_scene(self):
        p = self.obj
        p.windows.rects = (WALL,)
        p.icons.raw = MOUNT_STONES
        p.world.x = 237
        p.world.sync(WORK, p.desktop_platforms(self.now), self.now)
        return p

    def test_direct_transfer_keeps_paw_height(self):
        p = self.elevated_scene()
        self.advance(lambda p: p.route and p.route.index == 1)
        self.assertEqual(p.world.y, 614)
        self.advance(lambda p: p.climb.active)
        scene = p.climb.active
        self.assertEqual(scene.perch, p.world.support)
        self.assertEqual((scene.floor, scene.height), (574, 236))
        self.assertAlmostEqual(scene.x, p.world.x, places=2)
        self.assertTrue(p.climb.valid(p.world, (WALL,), p.interaction_id, self.now))
        p.climb.finish(self.now, p.world)
        self.assertEqual(p.world.y, WALL.top)
        self.assertTrue(p.climb.start_jump(p.world, (WALL,), self.now, p.interaction_id))

    def test_lost_wall_before_grip_retraces_icons(self):
        p = self.elevated_scene()
        self.advance(lambda p: p.route and p.route.index == 2)
        p.windows.rects = ()
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertTrue(p.route.recovering)

    def test_interruption_at_zero_rise_uses_gravity(self):
        p = self.elevated_scene()
        self.advance(lambda p: p.climb.active)
        p.climb.active.stage = "climbing"
        p.world.support = None
        p.cancel_climb(self.now)
        self.assertEqual(p.world.y, 574)
        self.assertIsNotNone(p.world.flight)
        self.advance(lambda p: p.world.support == p.world.ground)

    def test_changed_geometry(self):
        self.advance(lambda p: isinstance(p.world.support, IconPerch))
        self.obj.windows.rects = (WindowRect(3, 480, 350, 800, 648),)
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertTrue(self.obj.route.recovering)

    def test_missing_landing(self):
        self.advance(lambda p: p.world.flight and p.route.index == 2)
        self.obj.icons.raw = STONES[:2]
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertIsNone(self.obj.route)

    def test_disabled(self):
        self.advance(lambda p: isinstance(p.world.support, IconPerch))
        self.obj.state.data["edge_climb"] = False
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertIsNone(self.obj.route)

    def test_window_removed_during_anticipation(self):
        self.advance(lambda p: p.route and p.route.index == 3 and p.route.prepare_at)
        self.obj.windows.rects = ()
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertTrue(self.obj.route.recovering)

    def test_resized_window_while_perched(self):
        self.advance(lambda p: p.world.support and p.world.support.id == TOWER.id)
        self.obj.windows.rects = (WindowRect(3, 410, 360, 760, 648),)
        self.advance(lambda p: p.world.support == p.world.ground)
        self.assertFalse(self.obj.world.flight)

    def test_interrupted_approach_is_cancelled(self):
        self.advance(lambda p: p.climb.active)
        self.obj.windows.rects = ()
        self.advance(lambda p: not p.climb.active)
        self.assertEqual(self.obj.world.support, self.obj.world.ground)

    def test_token_and_timeout(self):
        p = self.obj
        trip = ConnectedTrip.begin(p.world, (TOWER,), p.state.data, p.motion.rng, 0, 0)
        for now, token in [(1, 1), (trip.deadline, 0)]:
            self.assertEqual(trip.next(p.world, p.state.data, p.motion.rng, now, token)[0], "abort")

    def test_more_than_one_window(self):
        p = self.obj
        work = (0, 0, 1300, 648)
        windows = (WindowRect(3, 410, 350, 725, 648), WindowRect(5, 726, 310, 1150, 648))
        p.windows.rects = windows
        w = World(work, 261, 644)
        w.sync(work, p.windows.scan(0, work) + p.icons.scan(0, work, windows, True), 0)
        routes = [ConnectedTrip.begin(w, windows, p.state.data, random.Random(seed), 0, 0)
                  for seed in range(5)]
        self.assertTrue(any({3, 5} <= {s.id for s, x in trip.stops} for trip in routes))

    def test_requires_return_and_energy(self):
        p = self.obj
        for energy, rects in [(64, (TOWER,)), (100, ()), (100, (WindowRect(4,480,350,810,648),))]:
            p.windows.rects = rects
            p.state.data["energy"] = energy
            p.world.sync(WORK, p.desktop_platforms(self.now), self.now)
            self.assertIsNone(ConnectedTrip.begin(p.world, rects, p.state.data, p.motion.rng, self.now, 0))
