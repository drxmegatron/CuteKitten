import random
import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import test_controls
from brain import DEFAULT
from desktop_icons import perches
from desktop_world import World, WindowRect
from live_rig import LivePlayer
from motion import Motion
from playful import Play, interests
from test_live_rig import FakeWorker


class PlayTests(unittest.TestCase):
    def setUp(self):
        self.work = (0, 0, 1000, 700)
        self.world = World(self.work, 280, 696)
        self.rect = WindowRect(5, 410, 300, 900, 700)
        self.motion = Motion(0,random.Random(19))
        self.data = deepcopy(DEFAULT)
        self.data.update(energy=100,fullness=100,affection=90,temperament=110)
        self.play = Play(0)

    def choose(self, name=None, pointer=None, now=20):
        self.play.request = name
        return self.play.choose(now,self.data,self.motion,self.world,[self.rect],pointer)

    def test_icon_without_window(self):
        pads = perches([(380,640,460,690)],self.work,[])
        self.world.sync(self.work,pads,0)
        self.assertEqual([p.kind for p in interests(self.world,[])],["icon"])
        self.play.request = "probe"
        self.assertEqual(self.play.choose(20,self.data,self.motion,self.world,[],None)[0],"probe")

    def test_geometry_limits(self):
        for rect in (WindowRect(2,410,300,480,700),WindowRect(3,410,300,880,620),
                     WindowRect(4,410,590,880,700)):
            self.assertFalse(any(target.cover for target in interests(self.world,[rect])))
        self.world.drop(0,300,480)
        self.assertEqual(list(interests(self.world,[self.rect])),[])

    def test_cooldowns_and_recent_locations(self):
        action,target = self.choose("investigate")
        self.assertIsNone(self.choose("investigate",now=21))
        self.assertEqual(self.play.recent[0][0],target.cell)
        self.assertNotEqual(self.choose(now=130)[0],action)

    def test_low_needs(self):
        for field in ("energy","fullness"):
            self.data[field]=20
            self.assertIsNone(self.choose("probe"))
            self.data[field]=100

    def test_hunt_requires_tracking_and_space(self):
        self.data["tracking"]=False
        self.assertIsNone(self.choose("hunt",(500,650)))
        self.data["tracking"]=True
        self.assertIsNone(self.choose("hunt",(80,650),now=40))
        self.assertEqual(self.choose("hunt",(500,650),now=60)[0],"hunt")

    def test_pointer_motion_expires(self):
        self.play.track(3,(100,200))
        self.play.track(4,(110,200))
        self.play.track(10,(110,200))
        self.assertEqual(self.play.moved,4)

    def test_visibility_and_interruption(self):
        _,target = self.choose("hide")
        self.play.hide(20,self.motion,target,1)
        self.assertEqual(self.play.visible_span(350,304),(0,60))
        self.assertEqual(self.play.visible_span(450,304),(0,0))
        pet = SimpleNamespace(motion=self.motion,world=self.world,windows=SimpleNamespace(rects=[]))
        self.play.update_hide(21,pet)
        self.assertIsNone(self.play.stage)
        self.assertEqual(self.motion.clip,"idle")

    def test_hidden_turn_then_reveal(self):
        _,target = self.choose("hide")
        self.motion.direction=1
        self.play.hide(20,self.motion,target,1)
        self.motion.enter("idle",25)
        pet = SimpleNamespace(motion=self.motion,world=self.world,windows=SimpleNamespace(rects=[self.rect]),
                              interaction_id=1,drag=None,blocked=lambda:False,state=SimpleNamespace(data={"live_rig":True}))
        self.play.update_hide(25,pet)
        self.assertEqual(self.play.stage,"waiting")
        self.play.update_hide(27,pet)
        self.assertEqual(self.motion.direction,-1)
        self.assertEqual(self.play.stage,"peeking")

    def test_live_request_reserves_only_required_room(self):
        for name,limit in (("probe",65),("investigate",65),("hunt",148)):
            worker=FakeWorker()
            player=LivePlayer(0,lambda:worker)
            self.assertFalse(player.start(1,self.data,0,0,limit-1,1,1,True,name))
            self.assertTrue(player.start(1,self.data,0,0,limit,1,1,True,name))
            self.assertEqual(worker.requests[0]["play"],name)
            player.cancel(2)
            self.assertTrue(worker.closed)

    def test_autonomy_has_variety(self):
        actions=set()
        for i in range(100):
            self.play=Play(0)
            self.play.track(19,(490,650))
            self.play.track(20,(500,650))
            choice=self.choose(pointer=(500,650))
            if choice:actions.add(choice[0])
        self.assertTrue({"hunt","burst","hide","investigate"} <= actions)


class RuntimeTests(unittest.TestCase):
    setUp = test_controls.ControlChecks.setUp
    stub = test_controls.ControlChecks.stub

    def setup_hunt(self):
        pet = self.obj
        pet.world = World((0,0,1000,700),280,696)
        pet.x,pet.y = 128,406
        pet.x0,pet.x1 = 0,1000
        pet.motion.first = False
        pet.playful.request = "hunt"
        pet.playful.due = 0
        pet.pointer = Mock(return_value=(495,610))
        pet.hunt_passthrough = Mock(return_value=True)
        pet.live = LivePlayer(0,FakeWorker)
        pet.state.data.update(live_rig=True,energy=100,fullness=100)
        return pet

    def test_hunt_yields_to_focus_and_requires_click_through(self):
        pet = self.setup_hunt()
        pet.focus_end = 999
        pet.play_tick(5,pet.state.data,None,None)
        pet.hunt_passthrough.assert_not_called()
        pet.focus_end = None
        pet.hunt_passthrough.return_value = False
        pet.play_tick(6,pet.state.data,None,None)
        pet.hunt_passthrough.assert_called_once_with(True)
        self.assertIsNone(pet.live.active)

    def test_distraction_redirects_at_safe_seam(self):
        pet = self.setup_hunt()
        pet.play_tick(5,pet.state.data,None,None)
        scene = pet.live.active
        self.assertEqual(scene.play,"hunt")
        scene.phase = "stalk"
        pet.playful.distracted = True
        pet.live_tick(5.1,pet.state.data,None,None)
        self.assertEqual(pet.live.redirect_target,"observe")

    def test_restore_only_after_pointer_clears(self):
        pet = self.setup_hunt()
        pet.playful.window = 1
        pet.state.data["live_rig"] = False
        pet.pointer.return_value = (250,620)
        pet.play_tick(6,pet.state.data,None,None)
        pet.hunt_passthrough.assert_not_called()
        pet.pointer.return_value = (600,620)
        pet.play_tick(7,pet.state.data,None,None)
        pet.hunt_passthrough.assert_called_once_with(False)
