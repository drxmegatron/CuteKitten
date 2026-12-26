import random
import shutil
import time
import unittest
from unittest.mock import patch
from brain import DEFAULT
from live_rig import LivePlayer,RigWorker,WORKER
import test_live_rig
import test_lifelike_runtime

class AmbientWorker(test_live_rig.FakeWorker):
    def respond(self,**changes):
        super().respond()
        r=self.requests[-1]
        self.reply.update(t=min(r["t"],3.2),duration=3.2,distance=0,x=0,ambient=True,expressions=True,revision=0,decision=None)
        self.reply.update(changes)

class ExpressionRuntimeTests(unittest.TestCase):
    def create(self):
        w=AmbientWorker();p=LivePlayer(0,lambda:w,random.Random(23))
        return p,w

    def test_ambient_requires_time_and_cooldown_and_keeps_story_schedule(self):
        p,w=self.create()
        self.assertFalse(p.start_ambient(1,DEFAULT,10,0,20,1,0,5))
        self.assertFalse(p.start_ambient(10,DEFAULT,10,0,20,1,0,3))
        self.assertTrue(p.start_ambient(10,DEFAULT,10,0,20,1,0,5))
        self.assertTrue(w.requests[0]["ambient"]);self.assertTrue(w.requests[0]["expressions"])
        self.assertEqual(w.requests[0]["limit"],0)
        due=p.due
        now=10;last=None
        while p.active:
            w.respond();now+=.05
            frame=p.step(now,0,20,0)
            if frame is not None:last=frame
            if now>15:self.fail("Ambient pause did not finish")
        self.assertTrue(last.done);self.assertTrue(last.ambient);self.assertEqual(last.x,10)
        self.assertEqual(p.due,due);self.assertGreater(p.idle_due,now);self.assertTrue(w.closed)

    def test_attention_event_without_moving_or_replanning(self):
        p,w=self.create();p.idle_demo=True
        p.start_ambient(0,DEFAULT,10,0,20,1,0,5)
        w.respond();p.step(.1,0,20,0)
        p.consider(.11,DEFAULT,(500,500,190))
        p.consider(.12,DEFAULT,(550,500,90))
        self.assertIsNotNone(p.active.attention)
        self.assertIsNone(p.redirect_target)
        self.assertFalse(p.request_redirect(.13,"pounce"))
        w.respond();p.step(.2,0,20,0)
        self.assertIn("attention",w.requests[-1])
        self.assertEqual(w.requests[-1]["limit"],0)

    def test_expression_frame_grid_remains_regular_after_late_poll(self):
        p,w=self.create();p.idle_demo=True
        p.start_ambient(0,DEFAULT,10,0,20,1,0,5)
        w.respond();p.step(.1,0,20,0)
        self.assertAlmostEqual(w.requests[-1]["t"],1/30)
        w.respond();p.step(.19,0,20,0)
        self.assertAlmostEqual(w.requests[-1]["t"],3/30)
        w.respond();p.step(.21,0,20,0)
        self.assertAlmostEqual(w.requests[-1]["t"],4/30)

    def test_ambient_cancellation_does_not_postpone_full_routine(self):
        p,w=self.create();p.idle_demo=True
        p.start_ambient(0,DEFAULT,10,0,20,1,0,5)
        due=p.due
        self.assertIsNone(p.step(.1,0,20,1))
        self.assertEqual(p.due,due);self.assertTrue(w.closed)

    @patch("pet.tk.PhotoImage")
    def test_desktop_uses_spare_idle_time_and_preserves_native_decision(self,photo):
        pet=test_lifelike_runtime.RuntimeTests().fake_pet()
        p,w=self.create();pet.live=p
        d=pet.state.data;d.update(live_rig=True,live_expressions=True)
        pet.motion.first=False;pet.motion.decide=15
        self.assertIsNotNone(pet.live_tick(10,d,None,None))
        self.assertTrue(p.active.ambient)
        w.respond();self.assertIsNotNone(pet.live_tick(10.1,d,None,None))
        self.assertEqual(pet.x,200);self.assertEqual(pet.motion.decide,15)
        self.assertIsNone(pet.live_tick(15,d,None,None))
        self.assertFalse(p.active);self.assertEqual(pet.motion.decide,15)

    @patch("pet.tk.PhotoImage")
    def test_idle_does_not_override_disabled_expressions_or_native_activity(self,photo):
        pet=test_lifelike_runtime.RuntimeTests().fake_pet()
        p,w=self.create();pet.live=p;pet.motion.first=False;pet.motion.decide=15
        d=pet.state.data;d.update(live_rig=True,live_expressions=False)
        self.assertIsNone(pet.live_tick(10,d,None,None));self.assertIsNone(p.active)
        d["live_expressions"]=True;pet.motion.clip="sit"
        self.assertIsNone(pet.live_tick(10,d,None,None));self.assertIsNone(p.active)

    @unittest.skipUnless(shutil.which("node"),"Node not installed")
    def test_real_ambient_worker_and_reaction(self):
        import os,subprocess
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.environ.get("LIVE_RIG_REQUIRED")!="1":self.skipTest("Optional canvas not installed")
        w=RigWorker()
        try:
            results=[]
            for i,(t,attention) in enumerate(((0,None),(1.2,None),(1.2,1.08))):
                r=dict(op="render",id=i,seed=23,mood="curious",t=t,limit=0,ambient=True,expressions=True)
                if attention is not None:r["attention"]=attention
                w.submit(r);deadline=time.monotonic()+8
                while time.monotonic()<deadline:
                    res=w.poll()
                    if res is not None:break
                    time.sleep(.005)
                else:self.fail("Worker timeout")
                self.assertEqual(res["x"],0);self.assertTrue(res["planted"]);self.assertTrue(res["ambient"])
                results.append(res)
            self.assertNotEqual(results[1]["png"],results[2]["png"])
        finally:
            w.close()
            if w.thread:w.thread.join(3)

if __name__=="__main__":unittest.main()
