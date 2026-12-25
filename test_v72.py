import unittest, random, math
from unittest.mock import patch, MagicMock
from play_world import ToyGame, release_velocity, approach_velocity
from desktop_world import World, Surface
from motion import CLIPS, Motion
from brain import DEFAULT, PetState
import test_controls

class ToyTests(unittest.TestCase):
    def test_120_play_sessions(self):
        r=random.Random(72)
        for i in range(120):
            lo=r.randint(0,50)+152;hi=lo+r.randint(210,1500)
            g=ToyGame(0,r.uniform(lo,hi),lo,hi,700)
            last=0.
            for frame in range(1800):
                t=(frame+1)/60
                f=g.step(t,CLIPS)
                self.assertTrue(lo<=g.x<=hi)
                self.assertTrue(lo-60<=g.ball<=hi+60)
                self.assertLessEqual(abs(g.v),111)
                self.assertLessEqual(f.index,CLIPS[f.clip]["n"]-1)
                if g.hits>last:self.assertLessEqual(abs(g.ball-g.x),86.1)
                last=g.hits
                if f.done:break
            self.assertTrue(f.done)
            self.assertEqual(g.hits,2)
    def test_no_fake_contact(self):
        g=ToyGame(0,400,152,1000,700)
        g.stage="pounce";g.phase=0.;g.ball=900
        g.step(3,CLIPS);self.assertEqual(g.hits,0)
        self.assertEqual(g.stage,"chase")
    def test_move_and_rebase(self):
        g=ToyGame(0,400,152,1000,700)
        old=g.ball
        self.assertTrue(g.rebase(182,1030,710,30))
        self.assertEqual(g.x,430);self.assertEqual(g.ball,old+30)
        self.assertFalse(g.rebase(100,200,710))
    def test_recent_drag(self):
        self.assertEqual(release_velocity([(0,1,1),(1,200,200)],1),(0,0))
        self.assertEqual(release_velocity([(0,0,0),(.09,100,-100)],.1),(440,-310))
        self.assertEqual(release_velocity([(0,0,0),(.03,100,-100)],.2),(0,0))
    def test_smooth_velocity(self):
        v=0
        for _ in range(60):v=approach_velocity(v,108,1/60)
        self.assertEqual(v,108)
        self.assertLess(approach_velocity(v,0,1/60),v)
    def test_momentum_lands(self):
        w=World((0,0,1600,900),800,600);w.sync(w.work,[],0)
        w.release(0,800,620,(400,-200))
        for i in range(180):
            w.step(i/60)
            if w.landed:break
        self.assertTrue(w.landed);self.assertEqual(w.support.id,0)
        self.assertGreater(w.x,800)
    def test_smooth_motion_toggle(self):
        m=Motion(0);m.request("walk",0);m.direction=1
        d=dict(DEFAULT)
        _,_,dx,_,delay=m.advance(1/60,d,12,(600,600))
        self.assertGreater(dx,0);self.assertLessEqual(delay,1/60)
        m=Motion(0);m.request("walk",0);m.direction=1
        _,_,dx,_,delay=m.advance(1/60,dict(d,smooth_motion=False),12,(600,600))
        self.assertEqual(dx,0)

class GameIntegration(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self):
        self.stub("pet.tk.Toplevel")
        p=self.obj;p.motion.enter("idle",p.motion.start)
        return p
    def tick(self,p,t):
        with patch("pet.time.monotonic",return_value=t):p.step()
    def test_play_completes_and_records(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):
            self.assertIn("roll",p.command("ball"))
        for i in range(1200):
            self.tick(p,t+i/60)
            if p.state.data["toy_hits"]>=2:break
        self.assertEqual(p.state.data["toy_hits"],2)
        self.assertIsNone(p.toy);self.assertIsNone(p.toy_window)
        self.assertIn(p.motion.clip,("groom","sit"))
        self.assertEqual(PetState(p.state.path).data["toy_hits"],2)
    def test_interrupts(self):
        p=self.configure();t=p.motion.start+1
        for cmd in ("feed","stop","study 25","desktop off"):
            p.focus_end=None;p.state.data.update(quiet=False,roam=True)
            p.motion.enter("idle",t)
            with patch("pet.time.monotonic",return_value=t):
                p.command("ball");p.step()
                self.assertIsNotNone(p.toy)
                p.command(cmd)
                self.assertIsNone(p.toy);self.assertIsNone(p.toy_window)
    def test_autoplay_eligibility(self):
        p=self.configure();t=p.motion.start+2
        p.toy_due=t-1
        p.state.data["energy"]=20;self.tick(p,t);self.assertIsNone(p.toy)
        p.state.data["energy"]=90;p.state.data["toy_auto"]=False;self.tick(p,t+.1);self.assertIsNone(p.toy)
        p.state.data["toy_auto"]=True;self.tick(p,t+.2);self.assertIsNotNone(p.toy)
        p.focus(25);self.assertIsNone(p.toy)
    def test_game_on_window_falls_when_closed(self):
        p=self.configure();t=p.motion.start+1;p.windows.ok=True
        plats=[Surface(1,500,1520,680,500)]
        p.windows.scan=lambda *a,**kw:plats
        p.command("desktop on")
        p.world.sync(p.work(),plats,t);p.world.release(t,900,680)
        p.x=p.world.x-152;p.y=p.world.y-290
        p.world.landed=False
        with patch("pet.time.monotonic",return_value=t):
            p.command("ball");p.step()
        self.assertIsNotNone(p.toy)
        plats.clear()
        self.tick(p,t+.1);self.assertIsNone(p.toy);self.assertIsNotNone(p.world.flight)
if __name__=="__main__":unittest.main()
