import os
import random
import time
import unittest
from unittest.mock import MagicMock, patch

from brain import DEFAULT
from controls import ACTIONS, MODES, mode, select_mode
from live_rig import RigWorker
from motion import CLIPS, Motion
from pet import Pet


class Refinement(unittest.TestCase):
    def setUp(self):
        self.motion = Motion(0, random.Random(21), daily=True)
        self.data = dict(DEFAULT,energy=95,fullness=95)

    def chase(self,t,x):
        return self.motion.advance(t,self.data,12,(600,600),cursor=(x,0))

    def test_brake_before_turning(self):
        m = self.motion
        m.request("chase",0)
        for i in range(1,31):
            self.chase(i/60,400)
        self.assertEqual(m.direction,1)
        for i in range(31,70):
            dx = self.chase(i/60,-400)[2]
            self.assertGreaterEqual(m.direction*dx,-1e-6)
            if i<40:
                self.assertEqual(m.direction,1)
        self.assertEqual(m.direction,-1)

    def test_walk_phase_matches_travel_even_on_second_loop(self):
        curve = CLIPS["walk"]["x"]
        self.motion.request("chase",0)
        distance = 0
        for i in range(1,460):
            name,index,dx,_,_ = self.chase(i/60,500)
            distance += dx
            self.assertEqual(name,"walk")
            phase = distance
            if phase>=curve[116]:
                phase=curve[20]+(phase-curve[20])%(curve[116]-curve[20])
            self.assertLessEqual(abs(curve[index]-phase),2.15)
        self.assertGreater(distance,2*curve[-1])

    def test_lost_pointer_stops(self):
        self.motion.request("chase",0)
        self.chase(.1,200)
        self.assertEqual(self.motion.advance(.2,self.data,12,(600,600))[0],"idle")
        self.assertEqual(self.motion.chase_vx,0)

    def test_keep_heading_when_space_suffices(self):
        for action in ("jump","run"):
            m = Motion(0)
            m.direction = 1
            m.request(action,0)
            m.advance(.1,self.data,12,(1400,650))
            self.assertEqual(m.direction,1)

    def test_exclusive_modes(self):
        p=MagicMock()
        p.state.data=dict(DEFAULT)
        p.break_end=p.focus_end=None
        def toggle(key):
            p.state.data[key]=not p.state.data[key]
        p.toggle.side_effect=toggle
        p.focus.side_effect=lambda:setattr(p,"focus_end",200)
        p.command.side_effect=lambda cmd:setattr(p,"focus_end",None)
        for desired in ("Quiet","Study","Study","Quiet","Autonomous"):
            select_mode(p,desired)
            self.assertEqual(mode(p),desired)
            self.assertFalse(p.state.data["quiet"] and p.focus_end)
        p.focus.assert_called_once()

    def test_panel_navigation_and_wake(self):
        self.assertEqual(ACTIONS,("Pet","Feed","Play","Talk","Sleep","Explore"))
        self.assertEqual(len(MODES),3)
        p=MagicMock()
        p.motion=self.motion
        p.focus_end=p.break_end=None
        p.state.data=self.data
        p.problem=""
        p.controls=None
        with patch("controls.tk.Toplevel"),patch("controls.tk.Frame"),patch("controls.tk.Label"),patch("controls.ttk.Button",side_effect=lambda *a,**kw:MagicMock()):
            Pet.show_controls(p)
            ui=p.dashboard
            ui.open("Manual animations")
            ui.back()
            self.assertEqual(ui.page,"Settings")
            ui.back()
            self.assertEqual(ui.page,"Home")
            self.motion.request("sleep",0)
            ui.refresh()
            ui.actions["Sleep"].configure.assert_called_with(text="Wake")
            ui.action("Sleep")
            p.command.assert_called_with("wake")

    def test_idle_cache_fits_loop(self):
        self.assertEqual(Pet.image.cache_info().maxsize,CLIPS["idle"]["n"])

    @unittest.skipUnless(os.environ.get("LIVE_RIG_REQUIRED")=="1","requires live renderer")
    def test_reap_workers_after_repeated_interruptions(self):
        for i in range(4):
            worker=RigWorker()
            try:
                worker.submit(dict(op="render",id=i,seed=21,mood="curious",t=1,expressions=True))
                if i%2:
                    timeout=time.monotonic()+10
                    while not (reply:=worker.poll()):
                        self.assertLess(time.monotonic(),timeout)
                        time.sleep(.01)
                    self.assertIn("png",reply)
            finally:
                worker.close()
                worker.thread.join(5)
            self.assertFalse(worker.thread.is_alive())
            self.assertIsNone(worker.process)
