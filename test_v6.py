"""Regression tests for the new offline activity library."""
import json
import math
import random
import unittest
from unittest.mock import patch
from brain import DEFAULT
from motion import Motion, CLIPS, NEW_ACTIONS, TRAVEL

class NewActivityTests(unittest.TestCase):
    def setUp(self):
        self.m=Motion(0,random.Random(12))
        self.d=dict(DEFAULT)
        self.d["roam"]=False

    def advance(self,t,room=(700,800),blocked=False):
        return self.m.advance(t,self.d,12,room,blocked)

    def test_new_actions_finish(self):
        for name in NEW_ACTIONS:
            self.m.enter("idle",0)
            self.m.request(name,0)
            spec=CLIPS[name]
            for i in range(spec["n"]):
                clip,frame,dx,dy,delay=self.advance(i/spec["fps"])
                self.assertEqual(clip,name)
                self.assertTrue(0 <= frame < spec["n"])
                self.assertTrue(math.isfinite(dx) and math.isfinite(dy) and delay > 0)
            if name=="sit":
                self.assertEqual(self.advance(spec["len"]+.01)[0],"sit")
                end=self.m.hold_until
                self.advance(end)
                self.assertEqual(self.advance(end+3)[0],"idle")
            else:
                self.assertEqual(self.advance(spec["len"]+.01)[0],"idle")

    def test_queued_groom_to_walk(self):
        self.m.request("groom",0)
        self.advance(1)
        self.m.request("walk",1)
        self.assertEqual(self.m.clip,"groom")
        self.assertEqual(self.m.queued,"walk")
        self.assertEqual(self.advance(6.01)[0],"walk")
        self.assertTrue(self.m.manual)

    def test_no_removed_action(self):
        self.assertFalse(self.m.request("roll",0))
        self.assertEqual(self.m.clip,"idle")
        self.assertNotIn("roll",CLIPS)

    def test_travel_bounded(self):
        for name in ("run","jump"):
            self.m.enter("idle",0)
            self.m.request(name,0)
            spec=CLIPS[name]
            self.assertEqual(len(spec["x"]),spec["n"])
            self.assertTrue(all(b>=a-1e-8 for a,b in zip(spec["x"],spec["x"][1:])))
            dx=sum(self.advance(i/spec["fps"],(15,75))[2] for i in range(spec["n"]))
            self.assertGreater(dx,0)
            self.assertLessEqual(dx,75)

    def test_focus_and_quiet(self):
        self.m.request("run",0)
        self.assertEqual(self.advance(.1,blocked=True)[0],"idle")
        self.d.update(quiet=True,roam=True)
        for t in range(1,500):
            self.assertEqual(self.advance(t,blocked=True)[0],"idle")

    def test_autonomous_variety(self):
        self.d.update(energy=90,fullness=80,affection=80,roam=True)
        seen={self.advance(t)[0] for t in range(3600)}
        self.assertTrue(set(NEW_ACTIONS)<=seen)
        self.d["roam"]=False
        for t in range(3600,7200):
            self.assertNotIn(self.advance(t)[0],TRAVEL)
