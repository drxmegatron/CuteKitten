import base64,os,shutil,subprocess,time,unittest
from unittest.mock import patch
from pathlib import Path
from brain import DEFAULT
from desktop_world import World,WindowRect
from edge_climb import EdgeClimber,edge_clear,expected_rise,duration,MOUNT,CYCLE,PAUSE,WORKER,HOP_LAUNCH,HOP_GRIP,HOP_SECOND_GRIP,ledge_plan,ledge_duration,ledge_expected,jump_plan,jump_duration,jump_expected,jump_flight_time,JUMP_WALK,JUMP_PREP,JUMP_APEX,JUMP_TRAVEL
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
        style=r.get("style","step")
        planted=(0 if HOP_LAUNCH<=t<HOP_GRIP else 1 if HOP_GRIP<=t<HOP_SECOND_GRIP else 4) if style=="hop" and phase=="mount" else 4
        reply=dict(id=r["id"],cycles=s,t=t,duration=D,rise=expected_rise(t,s),phase=phase,style=style,planted=planted,png=base64.b64encode(IDLE).decode())
        if style=="ledge":
            ph,rise,dx=ledge_expected(t,s,r["height"])
            reply.update(phase=ph,rise=rise,dx=dx,height=r["height"],duration=ledge_duration(s),planted=4)
        if style=="ledgejump":
            ph,rise,dx=jump_expected(t,r["height"])
            count=0 if ph=="flight" else 2 if ph=="prepare" and t-JUMP_WALK>=.52 or ph=="landing" and t-JUMP_WALK-JUMP_PREP-jump_flight_time(r["height"])<.16 else 4
            reply.update(phase=ph,rise=rise,dx=dx,height=r["height"],duration=jump_duration(r["height"]),planted=count)
        if self.error:reply.update(self.error)
        return reply
    def close(self):self.closed=True

class ClimbTests(unittest.TestCase):
    def fixture(self,side=1,style="step"):
        w=World(WORK,400,946);w.sync(WORK,[],0);w.x=w.ground.hi if side>0 else w.ground.lo
        worker=Worker();c=EdgeClimber(0,lambda:worker)
        self.assertTrue(c.start(w,[],side,0,7,cycles=3,style=style));self.assertTrue(c.mount(0,w))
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
    def test_hop_contact_windows_and_style_validation(self):
        w,c,worker=self.fixture(style="hop")
        for t,count in [(0,4),(1.20,0),(1.50,1),(1.65,4)]:
            c._request(t,t);req,_=c.pending
            reply=worker.poll();self.assertEqual(reply["planted"],count)
            c._validate(reply,req)
            if count<2:
                reply["planted"]=2
                with self.assertRaisesRegex(ValueError,"Invalid hop contact"):c._validate(reply,req)
        c._request(2,2);req,_=c.pending;reply=worker.poll();reply["planted"]=0
        with self.assertRaisesRegex(ValueError,"Lost wall grip"):c._validate(reply,req)
        reply["style"]="step"
        with self.assertRaisesRegex(ValueError,"response mismatch"):c._validate(reply,req)
        c.cancel(2,w)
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
            for i,(t,style) in enumerate([(0,"step"),(MOUNT/2,"step"),(MOUNT+CYCLE/2,"step"),(duration(3),"step"),(1.25,"hop"),(1.50,"hop")]):
                w.submit(dict(op="climb",id=i,cycles=3,t=t,style=style))
                end=time.monotonic()+6
                while time.monotonic()<end:
                    result=w.poll()
                    if result is not None:break
                    time.sleep(.005)
                else:self.fail("Climb renderer timeout")
                self.assertNotIn("error",result);self.assertAlmostEqual(result["rise"],expected_rise(t,3))
                self.assertEqual(result["id"],i);self.assertEqual(result["style"],style)
                if style=="hop":self.assertEqual(result["planted"],0 if t<HOP_GRIP else 1)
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
    def test_jump_command_selects_hop_and_returns_to_floor(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):
            self.assertIn("hop",p.command("climb jump right"))
        self.assertEqual(p.climb.active.style,"hop")
        for i in range(1,700):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if not p.climb_active():break
        self.assertTrue(self.worker.closed);self.assertEqual(p.world.support.id,0)
        self.assertEqual(p.world.y,p.world.ground.top)
        self.assertTrue(any(r["style"]=="hop" and HOP_LAUNCH<=r["t"]<HOP_GRIP for r in self.worker.requests))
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

class LedgeClimbTests(unittest.TestCase):
    def test_clearance_and_reachable_window(self):
        w=World(WORK,350,946);rect=WindowRect(12,500,651,1100,950)
        for side in (-1,1):
            plan=ledge_plan(w,[rect],side)
            self.assertIsNotNone(plan)
            self.assertEqual(plan[3],side)
            self.assertTrue(plan[2].contains(plan[5]+side*303))
        self.assertIsNone(ledge_plan(w,[WindowRect(12,500,651,1100,800)]))
        self.assertIsNone(ledge_plan(w,[WindowRect(12,500,380,1100,950)]))
        self.assertIsNone(ledge_plan(w,[rect,WindowRect(13,350,460,1200,940)]))
    def test_full_ledge_transfer_and_exact_destination_both_sides(self):
        for side in (-1,1):
            w=World(WORK,350,946);rect=WindowRect(12,500,651,1100,950)
            w.sync(WORK,[],0);worker=Worker();c=EdgeClimber(0,lambda:worker)
            self.assertTrue(c.start_ledge(w,[rect],side,0,7))
            s=c.active;w.x=s.x;self.assertTrue(c.mount(0,w));w.support=None
            phases=set()
            for i in range(1000):
                t=i/30
                self.assertTrue(c.valid(w,[rect],7,t))
                frame=c.step(t)
                if not frame:continue
                phases.add(frame.phase);w.x=s.x+side*frame.dx;w.y=s.floor-frame.rise
                if frame.done:c.finish(t,w);break
            self.assertEqual(phases,{"mount","ascend","crest","topwalk"})
            self.assertEqual(w.support.id,rect.id);self.assertEqual(w.y,rect.top)
            self.assertEqual(w.x,s.x+side*303);self.assertTrue(w.support.contains(w.x))
            self.assertTrue(worker.closed)
    def test_ledge_cancels_when_window_moves_and_rejects_bad_frame(self):
        w=World(WORK,350,946);rect=WindowRect(12,500,651,1100,950)
        worker=Worker();c=EdgeClimber(0,lambda:worker)
        self.assertTrue(c.start_ledge(w,[rect],1,0,7));s=c.active;w.x=s.x
        self.assertTrue(c.mount(0,w));w.support=None
        worker.error={"dx":5}
        with self.assertRaisesRegex(ValueError,"Invalid ledge trajectory"):c.step(0)
        self.assertFalse(c.valid(w,[WindowRect(12,500,652,1100,950)],7,.1))
        s.rise=50;w.y=s.floor-50;c.cancel(.1,w)
        self.assertTrue(worker.closed);self.assertIsNotNone(w.flight)
    def test_real_worker_ledge_protocol(self):
        if not shutil.which("node"):
            if os.getenv("LIVE_RIG_REQUIRED"):self.fail("Node required")
            self.skipTest("Node unavailable")
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.getenv("LIVE_RIG_REQUIRED")!="1":self.skipTest("Optional canvas not installed")
        worker=RigWorker(["node",str(WORKER)])
        try:
            for i,t in enumerate([0,3,7.9,8.6,9.5,10.9,12,ledge_duration(6)]):
                worker.submit(dict(op="climb",id=i,cycles=6,t=t,height=295,style="ledge"))
                end=time.monotonic()+6
                while time.monotonic()<end:
                    reply=worker.poll()
                    if reply is not None:break
                    time.sleep(.005)
                else:self.fail("Climb renderer timeout")
                self.assertNotIn("error",reply)
                ph,rise,dx=ledge_expected(t,6,295)
                self.assertEqual(reply["phase"],ph)
                self.assertAlmostEqual(reply["rise"],rise,places=6)
                self.assertAlmostEqual(reply["dx"],dx,places=6)
        finally:
            worker.close()
            if worker.thread:worker.thread.join(3)

class PetLedgeTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    configure=PetClimbTests.configure
    def test_command_lands_and_keeps_window_support(self):
        from desktop_world import surfaces_from_rects
        p=self.configure();t=p.motion.start+1
        rect=WindowRect(12,500,651,1100,950)
        p.windows.rects=[rect];p.windows.scan=lambda *a,**kw:surfaces_from_rects(p.windows.rects,WORK)
        p.world.x=352;p.x=200
        with patch("pet.time.monotonic",return_value=t):
            self.assertIn("pull",p.command("climb window right"))
        for i in range(1,1000):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if not p.climb_active():break
        self.assertTrue(self.worker.closed);self.assertEqual(p.world.support.id,12)
        self.assertEqual(p.world.x,655);self.assertEqual(p.world.y,651)
        with patch("pet.time.monotonic",return_value=t+(i+1)/30):p.step()
        self.assertEqual(p.world.support.id,12)


class WindowJumpTests(unittest.TestCase):
    def fixture(self,side):
        from desktop_world import surfaces_from_rects
        rect=WindowRect(12,500,651,1100,950);x=655 if side<0 else 945
        w=World(WORK,x,946);w.sync(WORK,surfaces_from_rects([rect],WORK),0)
        w.release(0,x,rect.top);return w,rect
    def test_safe_window_arc_and_both_directions(self):
        for side in (-1,1):
            w,rect=self.fixture(side);plan=jump_plan(w,[rect])
            self.assertIsNotNone(plan);self.assertEqual(plan[3],side)
            self.assertEqual(plan[4],w.x)
            self.assertTrue(w.ground.contains(w.x+side*JUMP_TRAVEL))
            blocker=WindowRect(13,200 if side<0 else 1100,730,500 if side<0 else 1500,950)
            plan=jump_plan(w,[rect,blocker])
            self.assertTrue(plan is None or plan[3]!=side)
        w,rect=self.fixture(1);w.snap_ground();self.assertIsNone(jump_plan(w,[rect]))
    def test_paired_jump_phases_land_exactly_on_floor(self):
        for side in (-1,1):
            w,rect=self.fixture(side);worker=Worker();c=EdgeClimber(0,lambda:worker)
            self.assertTrue(c.start_jump(w,[rect],0,9));s=c.active
            self.assertTrue(c.mount(0,w));w.support=None
            phases=set();peak=0
            for i in range(400):
                t=i/30;self.assertTrue(c.valid(w,[rect],9,t));f=c.step(t)
                if not f:continue
                phases.add(f.phase);peak=max(peak,f.rise)
                w.x=s.x+side*f.dx;w.y=s.floor-f.rise
                if f.done:c.finish(t,w);break
            self.assertEqual(phases,{"edgewalk","prepare","flight","landing"})
            self.assertAlmostEqual(peak,s.height+JUMP_APEX,delta=1)
            self.assertEqual(w.support.id,0);self.assertEqual(w.y,w.ground.top)
            self.assertEqual(w.x,s.x+side*JUMP_TRAVEL);self.assertTrue(worker.closed)
    def test_jump_worker_rejects_invalid_contact_and_motion(self):
        w,rect=self.fixture(1);worker=Worker();c=EdgeClimber(0,lambda:worker)
        self.assertTrue(c.start_jump(w,[rect],0,9));self.assertTrue(c.mount(0,w));w.support=None
        t=JUMP_WALK+JUMP_PREP+.2;c._request(t,t);req,_=c.pending;reply=worker.poll()
        self.assertEqual(reply["planted"],0);c._validate(reply,req)
        reply["planted"]=2
        with self.assertRaisesRegex(ValueError,"Invalid airborne contact"):c._validate(reply,req)
        reply["planted"]=0;reply["dx"]+=1
        with self.assertRaisesRegex(ValueError,"Invalid ledge trajectory"):c._validate(reply,req)
        self.assertFalse(c.valid(w,[WindowRect(12,500,650,1100,950)],9,.1))
        c.cancel(.1,w);self.assertTrue(worker.closed);self.assertIsNotNone(w.flight)
    def test_real_worker_ballistic_protocol(self):
        if not shutil.which("node"):
            if os.getenv("LIVE_RIG_REQUIRED"):self.fail("Node required")
            self.skipTest("Node unavailable")
        available=subprocess.run(["node","-e","require('@napi-rs/canvas')"],cwd=WORKER.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not available and os.getenv("LIVE_RIG_REQUIRED")!="1":self.skipTest("Optional canvas not installed")
        worker=RigWorker(["node",str(WORKER)]);height=295
        try:
            for i,t in enumerate([0,2,2.8,3.1,3.5,4,4.3,jump_duration(height)]):
                worker.submit(dict(op="climb",id=i,cycles=3,t=t,height=height,style="ledgejump"))
                end=time.monotonic()+6
                while time.monotonic()<end:
                    reply=worker.poll()
                    if reply is not None:break
                    time.sleep(.005)
                else:self.fail("Jump renderer timeout")
                self.assertNotIn("error",reply);ph,rise,dx=jump_expected(t,height)
                self.assertEqual(reply["phase"],ph);self.assertAlmostEqual(reply["rise"],rise,places=6);self.assertAlmostEqual(reply["dx"],dx,places=6)
        finally:
            worker.close()
            if worker.thread:worker.thread.join(3)

class PetJumpDownTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    configure=PetClimbTests.configure
    def test_jump_down_command_runs_and_returns_to_floor(self):
        from desktop_world import surfaces_from_rects
        p=self.configure();t=p.motion.start+1;rect=WindowRect(12,500,651,1100,950)
        p.windows.rects=[rect];p.windows.scan=lambda *a,**kw:surfaces_from_rects(p.windows.rects,WORK)
        p.world.sync(WORK,p.windows.scan(),t);p.world.release(t,655,651);p.x=503;p.y=361
        p.motion.enter("idle",t)
        with patch("pet.time.monotonic",return_value=t):
            self.assertIn("land softly",p.command("jump down"))
        for i in range(1,400):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if not p.climb_active():break
        self.assertTrue(self.worker.closed)
        self.assertEqual(p.world.support.id,0);self.assertEqual(p.world.x,345);self.assertEqual(p.world.y,946)
