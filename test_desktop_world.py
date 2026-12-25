import unittest,random,math
from unittest.mock import patch
from desktop_world import *
import test_controls
from types import SimpleNamespace

WORK=(0,0,1600,900)
class PhysicsTests(unittest.TestCase):
    def settle(self,w,start=0):
        for i in range(1,250):
            w.step(start+i/120)
            if w.landed:return i/120
        self.fail("No landing")
    def test_visible_ledge_filter(self):
        # Max/too-high and narrow ignored. Occlusion splits into safe strips.
        w=[WindowRect(2,650,350,950,780),WindowRect(1,100,650,1500,850),
           WindowRect(3,10,20,1500,700),WindowRect(4,0,500,250,700)]
        s=surfaces_from_rects(w,WORK)
        self.assertEqual([(p.left,p.right) for p in s if p.id==1],[(100,650),(950,1500)])
        self.assertFalse(any(p.id in (2,3,4) for p in s))
    def test_arc_safe_and_lands(self):
        w=World(WORK,800,0);p=Surface(7,400,1200,720)
        w.sync(WORK,[p],0)
        self.assertTrue(w.jump(0,p,850));ys=[]
        # A render tick at the exact launch instant must not snap back to floor.
        self.assertEqual(w.step(0)[0],"jump");self.assertIsNotNone(w.flight)
        for i in range(1,150):
            w.step(i/120);ys.append(w.y)
            if w.landed:break
        self.assertEqual(w.support.id,7)
        self.assertEqual(w.y,720);self.assertLess(min(ys),720)
        self.assertGreaterEqual(min(ys),FOOT)
        self.assertAlmostEqual(w.x,850,delta=1)
    def test_jump_reject_far_high(self):
        w=World(WORK,800,0);p=Surface(1,100,600,500);q=Surface(2,200,600,800)
        w.sync(WORK,[p,q],0)
        self.assertFalse(w.jump(0,p,350))
        self.assertFalse(w.jump(0,q,355))
    def test_window_moves_and_disappears(self):
        w=World(WORK,800,0);p=Surface(1,400,1200,700,400)
        w.sync(WORK,[p],0);w.release(0,800,700)
        w.sync(WORK,[Surface(1,430,1230,730,430)],1)
        self.assertEqual((w.x,w.y),(830,730))
        w.sync(WORK,[],2);self.assertIsNotNone(w.flight)
        self.settle(w,2);self.assertEqual(w.support.id,0)
    def test_occlusion_not_teleport(self):
        w=World(WORK,800,0);p=Surface(1,400,1300,700,400)
        w.sync(WORK,[p],0);w.release(0,800,700)
        w.sync(WORK,[Surface(1,900,1300,700,400)],1)
        self.assertEqual(w.x,800);self.assertIsNotNone(w.flight)
    def test_target_removed_midflight(self):
        w=World(WORK,800,0);p=Surface(1,400,1200,720)
        w.sync(WORK,[p],0);w.jump(0,p,850);w.step(.3)
        w.sync(WORK,[],.3);self.settle(w,.3)
        self.assertEqual(w.support.id,0)
    def test_landing_on_intermediate(self):
        w=World(WORK,800,0);p=Surface(1,400,1200,710)
        w.sync(WORK,[p],0);w.release(0,800,400);self.settle(w,0)
        self.assertEqual(w.support.id,1)
    def test_edge_walk_clamped(self):
        w=World(WORK,800,0);p=Surface(1,400,1200,720)
        w.sync(WORK,[p],0);w.release(0,800,720)
        self.assertTrue(w.walk(1000));self.assertEqual(w.x,p.hi)
        self.assertFalse(w.flight)
    def test_approach(self):
        w=World(WORK,1450,0);p=Surface(1,100,650,720)
        w.sync(WORK,[p],0);self.assertEqual(w.targets(),[])
        target,launch,tx=w.approach();self.assertEqual(target,p)
        self.assertLess(launch,w.x);self.assertTrue(p.contains(tx))
    def test_screen_resize(self):
        w=World(WORK,1500,0);w.sync((0,0,1000,700),[],1)
        if w.flight:self.settle(w,1)
        self.assertLessEqual(w.x,1000-HALF)
        self.assertEqual(w.y,696)
    def test_random_drops(self):
        rng=random.Random(42)
        for trial in range(120):
            w=World(WORK,800,0)
            platforms=[Surface(i+1,x,x+400,y) for i,(x,y) in enumerate([(100,380),(550,500),(900,710)])]
            w.sync(WORK,platforms,0);w.release(0,rng.uniform(152,1448),rng.uniform(300,896))
            if w.flight:self.settle(w)
            self.assertTrue(w.support.contains(w.x));self.assertAlmostEqual(w.y,w.support.top)

class PetPhysicsTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self):
        p=self.obj
        p.windows.ok=True
        self.platforms=[Surface(1,700,1590,680,700)]
        p.windows.scan=lambda *a,**kw:list(self.platforms)
        self.assertIn("enabled",p.command("desktop on"))
        return p
    def steps(self,p,t,seconds):
        for i in range(1,int(seconds*30)+1):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
    def test_command_jump_window_move_and_close(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):self.assertIn("Here I go",p.command("perch"))
        self.steps(p,t,2)
        self.assertEqual(p.world.support.id,1)
        x=p.world.x
        self.platforms=[Surface(1,680,1570,695,680)]
        self.steps(p,t+2,.4)
        self.assertAlmostEqual(p.world.x,x-20)
        self.assertEqual(p.world.y,695)
        self.platforms=[]
        self.steps(p,t+2.4,2)
        self.assertEqual(p.world.support.id,0)
        self.assertEqual(p.y,p.y1-294)
        p.command("desktop off");self.assertIsNone(p.world)
    def test_focus_suppression(self):
        p=self.configure();t=p.motion.start+1
        p.focus(25)
        p.world.next_explore=0
        self.assertIn("Finish focus",p.command("perch"))
        self.steps(p,t,5)
        self.assertIsNone(p.world.flight)
        self.assertEqual(p.world.support.id,0)
    def test_drag_drop_on_ledge(self):
        p=self.configure();t=p.motion.start+1
        p.drag=(0,0,p.x,p.y);p.dragged=True;p.x=900-152;p.y=680-290
        with patch("pet.time.monotonic",return_value=t):p.release(None)
        self.assertEqual(p.world.support.id,1)
    def test_airborne_action_deferred(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):
            p.command("perch");p.perform("feed")
        self.assertEqual(p.air_action,"feed")
        self.steps(p,t,1.4)
        self.assertEqual(p.motion.clip,"feed")
        self.assertIsNone(p.air_action)
if __name__=="__main__":unittest.main()
