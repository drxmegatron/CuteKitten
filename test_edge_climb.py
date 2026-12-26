import base64,os,shutil,subprocess,time,unittest
from unittest.mock import patch
from pathlib import Path
from brain import DEFAULT
from desktop_world import World,WindowRect
from edge_climb import EdgeClimber,edge_clear,expected_rise,duration,MOUNT,CYCLE,PAUSE,WORKER
from live_rig import RigWorker
import test_controls

WORK=(0,0,1600,950)
IDLE=(WORKER.parent.parent/"art/idle/0.png").read_bytes()

class Worker:
    def __init__(self):self.requests=[];self.closed=False;self.auto=True;self.error=None
    def submit(self,r):self.requests.append(r);self.pending=r
    def poll(self):
        if not self.auto:return None
        r=self.pending;s=r["cycles"];t=r["t"];D=duration(s);up=s*CYCLE
        phase="mount" if t<MOUNT else "dismount" if t>D-MOUNT else "ascend" if t<MOUNT+up else "pause" if t<MOUNT+up+PAUSE else "descend"
        reply=dict(id=r["id"],cycles=s,t=t,duration=D,rise=expected_rise(t,s),phase=phase,planted=4,png=base64.b64encode(IDLE).decode())
        if self.error:reply.update(self.error)
        return reply
    def close(self):self.closed=True

class ClimbTests(unittest.TestCase):
    def fixture(self,side=1):
        w=World(WORK,400,946);w.sync(WORK,[],0);w.x=w.ground.hi if side>0 else w.ground.lo
        worker=Worker();c=EdgeClimber(0,lambda:worker)
        self.assertTrue(c.start(w,[],side,0,7,cycles=3));self.assertTrue(c.mount(0,w))
        w.support=None
        return w,c,worker
    def test_clearance_obstructions_and_bounds(self):
        self.assertTrue(edge_clear(WORK,[],1,6));self.assertTrue(edge_clear(WORK,[],-1,6))
        self.assertFalse(edge_clear(WORK,[WindowRect(1,1400,600,1600,940)],1,6))
        self.assertFalse(edge_clear((0,0,1600,350),[],1,6))
        self.assertFalse(edge_clear(WORK,[],1,9))
    def test_paired_frames_ascent_descent_and_ground_return(self):
        for side in (-1,1):
            w,c,worker=self.fixture(side);peak=0;phases=set()
            for i in range(1000):
                now=i/30;frame=c.step(now)
                if not frame:continue
                self.assertEqual(frame.png,IDLE);phases.add(frame.phase)
                w.y=c.active.floor-frame.rise;peak=max(peak,frame.rise)
                if frame.done:c.finish(now,w);break
            self.assertAlmostEqual(peak,3*28*.58)
            self.assertEqual(phases,{"mount","ascend","pause","descend","dismount"})
            self.assertIsNone(c.active);self.assertTrue(worker.closed);self.assertEqual(w.support.id,0);self.assertEqual(w.y,w.ground.top)
    def test_slow_worker_does_not_advance_and_malformed_response_rejected(self):
        w,c,worker=self.fixture();worker.auto=False
        self.assertIsNone(c.step(.1));self.assertEqual(len(worker.requests),1);self.assertEqual(w.y,w.ground.top)
        worker.auto=True;worker.error={"rise":20}
        with self.assertRaises(ValueError):c.step(.2)
        c.cancel(.2,w);self.assertTrue(worker.closed);self.assertEqual(w.support.id,0)
    def test_mount_requires_at_least_two_planted_paws(self):
        w,c,worker=self.fixture()
        worker.error={"planted":1}
        with self.assertRaisesRegex(ValueError,"Lost wall grip"):c.step(.1)
        c.cancel(.1,w)
    def test_cancellation_releases_to_existing_fall(self):
        w,c,worker=self.fixture()
        c.active.rise=60;w.y=w.ground.top-60
        c.cancel(1,w);self.assertIsNotNone(w.flight);self.assertTrue(worker.closed)
        for i in range(100):
            w.step(1+i/60)
            if w.landed:break
        self.assertEqual(w.support.id,0)
    def test_real_worker_contract(self):
        if not shutil.which("node"):
            import os
            if os.getenv("LIVE_RIG_REQUIRED"):self.fail("Node required")
            self.skipTest("Node unavailable")
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.getenv("LIVE_RIG_REQUIRED")!="1":self.skipTest("Optional canvas not installed")
        w=RigWorker(["node",str(WORKER)])
        try:
            for i,t in enumerate([0,MOUNT/2,MOUNT+CYCLE/2,duration(3)]):
                w.submit(dict(op="climb",id=i,cycles=3,t=t))
                end=time.monotonic()+6
                while time.monotonic()<end:
                    result=w.poll()
                    if result is not None:break
                    time.sleep(.005)
                else:self.fail("Climb renderer timeout")
                self.assertNotIn("error",result);self.assertAlmostEqual(result["rise"],expected_rise(t,3))
                self.assertEqual(result["id"],i)
        finally:
            w.close()
            if w.thread:w.thread.join(3)

class PetClimbTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self,side=1):
        p=self.obj;self.stub("pet.rect_workarea",return_value=WORK)
        p.x0,p.y0,p.x1,p.y1=WORK;p.windows.ok=True;p.windows.rects=[];p.windows.scan=lambda *a,**kw:[]
        p.command("desktop on");p.world.x=p.world.ground.hi if side>0 else p.world.ground.lo;p.x=p.world.x-152
        p.motion.enter("idle",p.motion.start);p.motion.first=False
        p.state.data.update(toy_auto=False,live_rig=False,lifelike_motion=False)
        self.worker=Worker();p.climb=EdgeClimber(p.motion.start,lambda:self.worker)
        p.command("climb on");return p
    def test_actual_pet_full_excursion_and_original_floor(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):self.assertIn("approach",p.command("climb right"))
        peak=0
        for i in range(1,700):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            peak=max(peak,p.world.ground.top-p.world.y)
            if not p.climb_active():break
        self.assertGreater(peak,90);self.assertEqual(p.world.support.id,0);self.assertEqual(p.world.y,p.world.ground.top);self.assertTrue(self.worker.closed)
    def test_approach_uses_existing_walk_and_limits_boundary(self):
        p=self.configure(-1);p.world.x+=75;p.x=p.world.x-152;t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):self.assertIn("approach",p.command("climb left"))
        for i in range(1,240):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if p.climb_active() and p.climb.active.stage=="climbing":break
        self.assertEqual(p.climb.active.stage,"climbing");self.assertEqual(p.world.x,p.world.ground.lo)
    def test_window_occlusion_interrupts_and_falls(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):p.command("climb right")
        for i in range(1,150):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if p.climb.active and p.climb.active.rise>10:break
        self.assertGreater(p.climb.active.rise,10)
        p.windows.rects=[WindowRect(11,1400,600,1600,950)]
        with patch("pet.time.monotonic",return_value=t+(i+1)/30):p.step()
        self.assertFalse(p.climb_active());self.assertIsNotNone(p.world.flight);self.assertTrue(self.worker.closed)
    def test_disabled_and_focus_gate(self):
        p=self.configure();p.command("climb off")
        self.assertIn("climb on",p.command("climb right"))
        p.command("climb on");p.focus(25);self.assertIn("rest",p.command("climb left"))
