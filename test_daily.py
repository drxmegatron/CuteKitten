from copy import deepcopy
import random
import unittest

from brain import DEFAULT
from daily import simulate
from motion import Motion, CADENCE, CLIPS


class DailyTests(unittest.TestCase):
    def setUp(self):
        self.d = deepcopy(DEFAULT)
        self.d.update(energy=85, fullness=90, affection=75, roam=True, quiet=False)
        self.m = Motion(0, random.Random(20), daily=True)
        self.m.first = False
        self.room = (700,700)

    def tick(self, t, **kw):
        return self.m.advance(t,self.d,12,self.room,**kw)

    def test_wake_diversity(self):
        actions = set()
        for seed in range(50):
            m = Motion(0, random.Random(seed), daily=True)
            m.request("sleep",0,auto=True)
            m.nap_end = 10
            for t in range(15):
                m.advance(t,self.d,12,self.room)
            actions.add(m.daily.pending)
            self.assertEqual(len(m.sequence),1)
        self.assertEqual(actions,{"stretch","yawn","groom"})

    def test_hunt_settles_before_restarting(self):
        m = self.m
        m.daily.finish(m,1,self.d,self.room,"hunt",CADENCE)
        self.assertIn(m.daily.pending,("sit","groom"))
        self.assertEqual(self.tick(1.4)[0],"idle")
        self.assertIn(self.tick(3)[0],("sit","groom"))

    def test_contact_before_interaction(self):
        for clip in ("run","walk","jump"):
            m = Motion(0,random.Random(2),daily=True)
            m.request(clip,0,auto=True)
            m.advance(.4,self.d,12,self.room)
            m.request("pet",.45)
            self.assertEqual(m.clip,clip)
            self.assertEqual(m.queued,"pet")
            self.assertEqual(m.advance(CLIPS[clip]["len"],self.d,12,self.room)[0],"pet")

    def test_feed_is_prompt_on_foot(self):
        self.m.request("walk",0,auto=True)
        self.tick(.8)
        self.m.request("feed",.81)
        self.assertEqual(self.tick(.9)[0],"feed")

    def test_inactive_nap_still_interruptible(self):
        self.m.request("sleep",700,auto=True)
        self.assertGreaterEqual(self.m.nap_end,1000)
        self.tick(710)
        self.m.request("pet",720)
        self.assertEqual(self.tick(721)[0],"wake")
        self.assertEqual(self.tick(724)[0],"pet")

    def test_sit_unwinds_then_recovers(self):
        self.m.request("sit",0,auto=True)
        self.tick(2)
        self.m.request("pet",2.1)
        self.assertIsNotNone(self.m.reverse_from)
        self.assertEqual(self.tick(2.11)[0],"sit")
        self.assertEqual(self.tick(4)[0],"pet")
        self.assertEqual(self.tick(6)[0],"idle")

    def test_focus_cancels_pending(self):
        self.m.daily.finish(self.m,0,self.d,self.room,"hunt",CADENCE)
        self.tick(.1,blocked=True,study=True)
        self.assertFalse(self.m.sequence)
        self.assertIsNone(self.m.daily.pending)
        self.assertIn(self.tick(5,blocked=True,study=True)[0],("sit","bed"))

    def test_focus_during_jump_keeps_landing(self):
        self.m.request("jump",0,auto=True)
        self.m.sequence = ["run"]
        self.tick(.75)
        self.assertEqual(self.tick(1.2,blocked=True,study=True)[0],"jump")
        self.assertFalse(self.m.sequence)
        self.assertEqual(self.tick(2.5,blocked=True,study=True)[0],"idle")

    def test_drive_competition(self):
        drives = self.m.daily.drives
        baseline = drives(self.m,self.d,0,self.room)
        self.assertGreater(drives(self.m,self.d,100,self.room)["walk"],baseline["walk"])
        self.d.update(energy=28, fullness=20, affection=12)
        tired = drives(self.m,self.d,0,self.room)
        self.assertLess(tired["play"],baseline["play"])
        self.assertGreater(tired["sit"],baseline["sit"])

    def test_eligible_drives_do_not_starve(self):
        m = self.m
        m.nap_due = m.sit_due = 1e9
        for t in range(0,900,10):
            action = m.choice(t,self.d,12,self.room)
            if action in CADENCE:
                m.recent[action] = t
            if t>300:
                for a, (_, limit) in CADENCE.items():
                    self.assertLessEqual(t-m.recent.get(a,0),limit+80)

    def test_walk_to_familiar_rest_and_sleep(self):
        self.d.update(energy=31,rest_zones=[0,100,0])
        self.room = (120,880)
        self.assertEqual(self.tick(3)[0],"walk")
        self.assertEqual(self.m.direction,1)
        self.assertGreater(self.tick(5)[2],0)
        self.tick(8)
        self.assertEqual(self.tick(10)[0],"bed")
        self.assertEqual(self.tick(17)[0],"sleep")

    def test_short_ledge_no_walk(self):
        self.room = (35,100)
        self.d["energy"] = 30
        self.assertEqual(self.tick(3)[0],"bed")

    def test_late_change_cancels_stride(self):
        for reason in ("startle","energy","space","hunger"):
            m = Motion(0,random.Random(6),daily=True)
            m.first = False
            m.sequence = ["walk"]
            m.daily.pending = "walk"
            data = self.d.copy()
            room = self.room
            if reason=="startle":
                m.startle_until = 9
            elif reason=="energy":
                data["energy"] = 20
            elif reason=="hunger":
                data["fullness"] = 12
            else:
                room = (40,40)
            self.assertEqual(m.advance(3,data,12,room)[0],"idle")
            self.assertFalse(m.sequence)

    def test_no_flip_during_linked_stride(self):
        self.m.direction = 1
        self.m.sequence = ["walk"]
        self.m.daily.pending = "walk"
        self.room = (1000,325)
        self.tick(3)
        self.assertEqual(self.m.direction,1)
        self.assertGreater(self.tick(5)[2],0)

    def test_day(self):
        for t, counts in simulate():
            pass
        self.assertEqual(t,86400)
        self.assertLessEqual(abs(counts["wake"]-counts["sleep"]),1)
        for action in (*CADENCE,"sleep","wake"):
            self.assertGreater(counts[action],10)
