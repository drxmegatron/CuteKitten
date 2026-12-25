import unittest,random
from unittest.mock import patch
from head_bridge import HeadBridge,HEAD_ART,PATCHES
from motion import Motion
from brain import DEFAULT
import test_controls
class BridgeChecks(unittest.TestCase):
    def test_both_axes_and_return(self):
        h=HeadBridge()
        seen=set()
        for i in range(170):
            t=i*.02
            r=h.select(t,"seat_front_breathe",0,1,250,-250,True,3.4-t)
            if r:
                key,gx,gy,delay=r; y,p=map(int,key.split("_"));seen.add((y,p))
                self.assertTrue((HEAD_ART/f"{key}.png").is_file())
                if (gx,gy)!=(0,0):
                    self.assertIn(f"{gx}_{gy}",PATCHES[key])
                self.assertGreater(delay,0)
        self.assertTrue(any(y>10 and p>10 for y,p in seen))
        self.assertLess(abs(h.model.yaw),3)
        self.assertLess(abs(h.model.pitch),2)
    def test_incompatible_animation_never_replaced(self):
        h=HeadBridge()
        for clip in ("idle","walk","sleep","seat_front_groom","seat_side_breathe","seat_three_look","sit_front"):
            self.assertIsNone(h.select(1,clip,0,1,250,-250,True))
    def test_quiet_disabled_and_mirror_reset(self):
        h=HeadBridge()
        for i in range(40):h.select(i*.02,"seat_front_look",0,1,200,-150,True)
        self.assertIsNone(h.select(.81,"seat_front_look",0,1,200,-150,False))
        self.assertEqual(h.model.yaw,0)
        h.select(.82,"seat_front_look",0,-1,-200,-150,True)
        self.assertLessEqual(h.model.yaw,0)
    def test_fixed_survives_transition(self):
        h=HeadBridge();h.fixed=(0,40,0,0);h.fixed_until=8
        self.assertIsNone(h.select(1,"wake",0,1,None,None,False))
        for i in range(35):h.select(4+i*.02,"seat_front_breathe",4,1,None,None,True)
        self.assertGreater(h.model.pitch,20)
        h.select(8.1,"sleep",8,1,None,None,False)
        self.assertIsNone(h.fixed)
class PetIntegration(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def test_real_step_switches_assets(self):
        p=self.obj
        t=p.motion.start
        p.motion.next_sit_view="sit_front";p.motion.request("sit",t)
        p.root.winfo_pointerxy.return_value=(p.x-220,p.y-220)
        seen=set()
        for i in range(180):
            with patch("pet.time.monotonic",return_value=t+i/30):
                p.step()
            seen.add(p.last_stamp[0])
        self.assertIn("head643",seen)
        self.assertIn("sit_front",seen)
        # Pet command interrupts through the existing pose scheduler.
        with patch("pet.time.monotonic",return_value=t+6):
            p.command("feed")
        for i in range(90):
            with patch("pet.time.monotonic",return_value=t+6+i/30):p.step()
        self.assertNotEqual(p.last_stamp[0],"head643")
        self.assertEqual(p.motion.clip,"feed")
    def test_head_toggle_and_focus(self):
        p=self.obj
        p.command("head off")
        self.assertFalse(p.state.data["head_tracking"])
        p.command("head on")
        self.assertTrue(p.state.data["head_tracking"])
        p.focus(25)
        self.assertIn("paused",p.command("look up"))
    def test_fixed_turn_command(self):
        p=self.obj;p.motion.direction=-1
        self.assertIn("look",p.command("look left"))
        self.assertEqual(p.head.fixed[0],85)
        self.assertEqual(p.motion.sit_view,"sit_front")
        p.command("feed")
        self.assertIsNone(p.head.fixed)
if __name__=="__main__":unittest.main()
