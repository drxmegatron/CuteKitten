import base64
import math
import random
import shutil
import os
import subprocess
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock,patch

from brain import DEFAULT
from lifelike import W,H
from live_rig import LivePlayer,RigWorker,WORKER
import test_lifelike_runtime

IDLE=(WORKER.parent.parent/"art/idle/0.png").read_bytes()

class FakeWorker:
    def __init__(self):
        self.requests=[];self.reply=None;self.closed=False
    def submit(self,r):
        self.requests.append(r)
    def poll(self):
        r=self.reply;self.reply=None;return r
    def close(self):self.closed=True
    def respond(self,**changes):
        r=self.requests[-1]
        t=min(r["t"],10)
        self.reply=dict(id=r["id"],seed=r["seed"],mood=r["mood"],t=t,duration=10,
                        distance=0 if r["mood"]=="relaxed" else 147.32,
                        x=0 if r["mood"]=="relaxed" else 147.32*t/10,
                        planted=True,phase="observe",png=base64.b64encode(IDLE).decode())
        self.reply.update(changes)

class LiveTests(unittest.TestCase):
    def create(self,x=200,lo=0,hi=700,direction=1):
        worker=FakeWorker();p=LivePlayer(0,lambda:worker,random.Random(5));p.demo=True
        self.assertTrue(p.start(0,DEFAULT,x,lo,hi,direction,32))
        return p,worker

    def test_default_disabled_and_async_single_flight(self):
        self.assertFalse(DEFAULT["live_rig"])
        p,w=self.create()
        for t in (.01,.02,.05):
            self.assertIsNone(p.step(t,0,700,32))
            self.assertEqual(len(w.requests),1)
            self.assertEqual(p.last_x,200)
        w.respond()
        f=p.step(.1,0,700,32);self.assertEqual(f.x,200);self.assertEqual(f.png,IDLE)
        self.assertEqual(len(w.requests),2)
        w.respond()
        self.assertIsNone(p.step(.11,0,700,32)) # don't display a future pose
        self.assertEqual(len(w.requests),2)
        f=p.step(.15,0,700,32)
        self.assertAlmostEqual(f.x,200+147.32*f.t/10)
        self.assertEqual(len(w.requests),3)

    def test_direction_and_narrow_ground(self):
        p,w=self.create(x=690,direction=1);self.assertEqual(p.active.direction,-1)
        w.respond();p.step(.1,0,700,32);w.respond()
        f=p.step(.15,0,700,32);self.assertLess(f.x,690)
        p,w=self.create(x=15,hi=30);self.assertEqual(p.active.mood,"relaxed")

    def test_invalidate_on_token_bounds_and_suspend(self):
        for t,hi,token in [(.1,700,33),(.1,210,32),(1.3,700,32)]:
            p,w=self.create();w.respond()
            self.assertIsNone(p.step(t,0,hi,token))
            self.assertTrue(w.closed);self.assertIsNone(p.active)

    def test_rejects_malformed_stale_or_unsafe_response(self):
        for bad in (dict(id=-1),dict(x=900),dict(distance=190),dict(t=math.nan),dict(png="not base64"),dict(phase="bad"),dict(planted=False)):
            p,w=self.create();w.respond(**bad)
            with self.assertRaises((ValueError,KeyError)):p.step(.1,0,700,32)
            p.cancel(.1)
            self.assertTrue(w.closed)

    def test_startup_timeout_with_responsive_ui(self):
        p,w=self.create()
        for i in range(1,51):self.assertIsNone(p.step(i/10,0,700,32))
        with self.assertRaises(TimeoutError):p.step(5.1,0,700,32)
        p.cancel(5.1);self.assertTrue(w.closed)

    def test_entire_scene_returns_neutral_and_closes_worker(self):
        p,w=self.create()
        t=0;last=None
        while p.active:
            w.respond()
            t+=.05
            f=p.step(t,0,700,32)
            if f is not None:last=f
            if t>15:self.fail("Scene did not finish")
        self.assertTrue(last.done);self.assertAlmostEqual(last.x,347.32)
        self.assertTrue(w.closed);self.assertGreater(p.due,t+60)

    def test_fresh_seed_for_each_scene(self):
        p,w=self.create();seed=p.active.seed;p.cancel(1);p.demo=True
        self.assertTrue(p.start(2,DEFAULT,200,0,700,1,33))
        self.assertNotEqual(seed,p.active.seed)

    @patch("pet.tk.PhotoImage")
    def test_desktop_live_wait_pair_and_user_interrupt(self,photo):
        pet=test_lifelike_runtime.RuntimeTests().fake_pet();p,w=self.create()
        pet.live=p;pet.interaction_id=32
        d=pet.state.data;d["live_rig"]=True
        self.assertIsNotNone(pet.live_tick(.01,d,None,None))
        self.assertEqual(pet.x,200);photo.assert_not_called()
        w.respond()
        self.assertIsNotNone(pet.live_tick(.1,d,None,None))
        photo.assert_called_once();self.assertEqual(pet.x,200)
        w.respond();pet.drag=(0,0,0,0)
        self.assertIsNone(pet.live_tick(.2,d,None,None))
        self.assertIsNone(p.active);self.assertTrue(w.closed)

    @patch("pet.tk.PhotoImage")
    def test_renderer_failure_retains_cached_mode(self,photo):
        pet=test_lifelike_runtime.RuntimeTests().fake_pet();p,w=self.create()
        pet.live=p;pet.interaction_id=32
        d=pet.state.data;d["live_rig"]=True
        w.respond(error="failed")
        self.assertIsNone(pet.live_tick(.1,d,None,None))
        self.assertFalse(d["live_rig"]);self.assertTrue(d["lifelike_motion"])
        self.assertEqual(pet.x,200);photo.assert_not_called();self.assertTrue(w.closed)

    @unittest.skipUnless(shutil.which("node"),"Node not installed")
    def test_real_worker_round_trip(self):
        # Normal-mode test runs need not install the optional dependency.
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.environ.get("LIVE_RIG_REQUIRED")!="1":
            self.skipTest("Optional live canvas dependency not installed")
        w=RigWorker()
        try:
            for i,t in enumerate((0,3.25,5.1)):
                w.submit(dict(op="render",id=i,seed=23,mood="curious",t=t))
                deadline=time.monotonic()+8
                while True:
                    r=w.poll()
                    if r is not None:break
                    if time.monotonic()>deadline:self.fail("Live worker timeout")
                    time.sleep(.005)
                self.assertEqual(r["id"],i);self.assertFalse(r.get("error"))
                png=base64.b64decode(r["png"])
                self.assertEqual(png,IDLE) if i==0 else self.assertNotEqual(png,IDLE)
        finally:
            w.close()
            if w.thread:w.thread.join(3)
        self.assertFalse(w.thread.is_alive())

if __name__=="__main__":unittest.main()
