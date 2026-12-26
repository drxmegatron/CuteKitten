import random
import shutil
import time
import unittest
from live_rig import LivePlayer,RigWorker
from brain import DEFAULT
import test_live_rig

class RedirectWorker(test_live_rig.FakeWorker):
    def __init__(self):
        super().__init__();self.revision=0;self.duration=10;self.distance=147.32
    def respond(self,accept=True,**changes):
        super().respond()
        r=self.requests[-1];decision=None
        if "redirect" in r:
            decision=dict(id=r["id"],target=r["redirect"],status="accepted" if accept else "rejected")
            if accept:
                self.revision+=1
                decision["seam"]=r["t"]+.8
                self.duration=6.0
                self.distance=60.0
        self.reply.update(revision=self.revision,decision=decision,duration=self.duration,distance=self.distance,
                          x=self.distance*min(r["t"],self.duration)/self.duration,t=min(r["t"],self.duration))
        self.reply.update(changes)

class RedirectTests(unittest.TestCase):
    def create(self):
        w=RedirectWorker();p=LivePlayer(0,lambda:w,random.Random(5));p.demo=True
        self.assertTrue(p.start(0,DEFAULT,200,0,700,1,0))
        w.respond()
        p.step(.1,0,700,0)
        return p,w

    def accepted(self,p,w,target="long_stretch"):
        self.assertTrue(p.request_redirect(.11,target))
        # First ordinary request is in flight, so the redirect goes on the next request.
        w.respond()
        p.step(.2,0,700,0)
        self.assertEqual(w.requests[-1]["redirect"],target)
        w.respond()
        return p.step(.3,0,700,0)

    def test_redirect_changes_only_future_plan_and_preserves_single_flight(self):
        p,w=self.create()
        self.assertEqual(p.active.revision,0)
        f=self.accepted(p,w)
        self.assertEqual(f.decision["status"],"accepted")
        self.assertEqual(f.revision,1);self.assertEqual(p.active.duration,6)
        self.assertEqual(p.active.distance,60)
        self.assertEqual(p.active.limit,160)
        self.assertGreater(f.decision["seam"],f.t)
        self.assertAlmostEqual(f.x,200+p.active.offset)
        self.assertNotIn("redirect",w.requests[-1])

    def test_rejects_unrequested_revision_or_changed_distance(self):
        for change in (dict(revision=1),dict(distance=50),dict(decision={"id":1})):
            p,w=self.create();w.respond(**change)
            with self.assertRaises(ValueError):p.step(.2,0,700,0)
            p.cancel(.2)

    def test_rejects_mismatched_or_unsafe_redirect_response(self):
        for changes in (dict(revision=0),dict(distance=190),dict(decision={"id":-1,"target":"observe","status":"accepted","seam":2})):
            p,w=self.create();p.request_redirect(.11,"observe")
            w.respond();p.step(.2,0,700,0)
            w.respond(**changes)
            with self.assertRaises(ValueError):p.step(.3,0,700,0)
            p.cancel(.3)

    def test_cancel_during_queued_redirect(self):
        p,w=self.create();p.request_redirect(.11,"observe")
        w.respond();p.step(.2,0,700,0)
        w.respond()
        self.assertIsNone(p.step(.3,0,700,1))
        self.assertTrue(w.closed)
        self.assertIsNone(p.active)
        self.assertIsNone(p.redirect_target)

    def test_autonomous_attention_and_needs_queue_only_once(self):
        p,w=self.create();p.active.last_t=2
        p.consider(.11,DEFAULT,(500,500,190))
        p.consider(.12,DEFAULT,(501,500,100)) # movement of Ginger alone is not input
        self.assertIsNone(p.redirect_target)
        p.consider(.13,DEFAULT,(500,500,190))
        p.consider(.14,DEFAULT,(550,500,90))
        self.assertEqual(p.redirect_target,"observe")
        self.assertTrue(p.auto_reacted)
        p.redirect_target=None
        p.consider(.2,dict(DEFAULT,energy=20),None)
        self.assertIsNone(p.redirect_target)
        p,w=self.create();p.active.last_t=3
        p.consider(.2,dict(DEFAULT,fullness=20))
        self.assertEqual(p.redirect_target,"observe")

    def test_manual_request_replaces_unsent_auto_request(self):
        p,w=self.create();p.active.last_t=3
        p.consider(.11,dict(DEFAULT,energy=40))
        self.assertEqual(p.redirect_target,"long_stretch")
        self.assertTrue(p.request_redirect(.12,"paw_probe"))
        self.assertEqual(p.redirect_target,"paw_probe")

    @unittest.skipUnless(shutil.which("node"),"Node not installed")
    def test_real_worker_replans_in_place(self):
        # Match Stage 11's optional dependency detection.
        import os,subprocess
        from live_rig import WORKER
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.environ.get("LIVE_RIG_REQUIRED")!="1":self.skipTest("Optional canvas not installed")
        w=RigWorker()
        def ask(i,t,redirect=None):
            request=dict(op="render",id=i,seed=23,mood="curious",t=t,limit=160)
            if redirect:request["redirect"]=redirect
            w.submit(request);deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                result=w.poll()
                if result is not None:return result
                time.sleep(.005)
            self.fail("Live renderer timed out")
        try:
            before=ask(1,4.2)
            changed=ask(2,4.2,"long_stretch")
            self.assertEqual(changed["png"],before["png"])
            self.assertEqual(changed["revision"],1)
            self.assertEqual(changed["decision"]["status"],"accepted")
            self.assertLess(changed["distance"],before["distance"])
            after=ask(3,changed["decision"]["seam"]+.5)
            self.assertEqual(after["phase"],"long_stretch")
        finally:
            w.close()
            if w.thread:w.thread.join(3)

if __name__=="__main__":unittest.main()
