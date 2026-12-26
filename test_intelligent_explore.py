import copy,random,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from brain import DEFAULT,PetState
from desktop_world import Surface,World
from intelligent_explore import Journey,Goal,mapping,choose_goal,goal_for,remember,zone,path_score
import test_controls

WORK=(0,0,1600,950)
LOW=Surface(1,450,1060,770,450)
HIGH=Surface(2,900,1470,600,900)
def world():
    w=World(WORK,400,946);w.sync(WORK,[LOW,HIGH],0);return w
def data():return copy.deepcopy(DEFAULT)

class JourneyTests(unittest.TestCase):
    def setUp(self):
        self.w=world();self.d=data();self.rng=random.Random(4)
    def top_journey(self):
        g=mapping(self.w);p=next(p for p in g.points if p.window==2 and p.id in g.routes())
        return Journey(goal_for(g,p),0,0)
    def run_journey(self,j,change=None):
        w=self.w;now=0;trace=[];last=None;changed=False
        for i in range(1,2000):
            now=i/30
            if change and not changed and change(w,j,now):changed=True
            if w.flight:
                result=w.step(now)
                if result and result[0]=="land":j.landed(now);trace.append(("land",w.support.id))
                continue
            act,wp=j.next(w,self.d,self.rng,now,j.token)
            if act!=last:trace.append((act,w.support.id));last=act
            if act=="walk":w.walk(j.limit_walk(w,3 if wp.x>w.x else -3))
            if act=="jump":
                self.assertTrue(w.jump(now,wp.surface,wp.x));j.launched(j.token)
            if act in ("arrived","abort"):return act,trace
        self.fail("route did not finish")
    def test_multistep_journey_uses_world_physics(self):
        j=self.top_journey();act,trace=self.run_journey(j)
        self.assertEqual(act,"arrived");self.assertEqual(self.w.support.id,2)
        self.assertIn(("land",1),trace);self.assertIn(("land",2),trace);self.assertGreaterEqual(j.jumps,2)
    def test_moves_and_replans(self):
        j=self.top_journey()
        def change(w,j,now):
            if now>1 and not w.flight:
                w.sync(WORK,[LOW,Surface(2,940,1510,615,940)],now);return True
            return False
        act,_=self.run_journey(j,change)
        self.assertEqual(act,"arrived");self.assertEqual(self.w.support.id,2)
        self.assertEqual(self.w.y,615)
    def test_disappearing_goal_retargets_or_aborts_safely(self):
        j=self.top_journey()
        def change(w,j,now):
            if now>1:
                w.sync(WORK,[LOW],now);return True
            return False
        act,_=self.run_journey(j,change)
        self.assertIn(act,("arrived","abort"));self.assertNotEqual(self.w.support.id,2)
        self.assertTrue(self.w.support.contains(self.w.x))
    def test_cancellation_and_no_progress(self):
        j=self.top_journey();self.assertEqual(j.next(self.w,self.d,self.rng,0,99)[0],"abort")
        self.w.x=200
        j=self.top_journey();self.assertEqual(j.next(self.w,self.d,self.rng,0,0)[0],"walk")
        self.assertEqual(j.next(self.w,self.d,self.rng,6,0)[0],"abort")
    def test_novelty_and_positive_association_influence_score(self):
        g=mapping(self.w);p=next(p for p in g.points if p.window==1 and p.id in g.routes())
        route=g.routes()[p.id];z=zone(WORK,p.x,p.y)
        a=path_score(g,p,route,self.d,random.Random(7))
        for _ in range(8):remember(self.d,WORK,p.x,p.y)
        b=path_score(g,p,route,self.d,random.Random(7));self.assertLess(b,a)
        self.d["energy"]=45
        a=path_score(g,p,route,self.d,random.Random(7))
        for _ in range(3):remember(self.d,WORK,p.x,p.y,"explore_favorites")
        self.assertGreater(path_score(g,p,route,self.d,random.Random(7)),a)
    def test_memory_is_local_bounded_and_persistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=PetState(Path(tmp)/"state.json")
            for _ in range(1003):remember(p.data,WORK,800,600)
            remember(p.data,WORK,800,600,"explore_favorites");p.save()
            q=PetState(p.path);self.assertEqual(max(q.data["explore_visits"]),1000)
            self.assertEqual(sum(q.data["explore_favorites"]),1)
    def test_no_climb_or_icon_route_is_executable(self):
        self.w.sync(WORK,[Surface(7,500,1200,320)],0)
        self.assertIsNone(Journey.begin(self.w,self.d,self.rng,0,0))

class PetJourneyTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self):
        p=self.obj
        # Do not depend on the real Windows CI monitor resolution or taskbar.
        self.stub("pet.rect_workarea",return_value=WORK)
        p.x0,p.y0,p.x1,p.y1=WORK
        p.windows.ok=True;p.windows.scan=lambda *a,**kw:[LOW,HIGH]
        p.command("desktop on");p.world.x=400;p.x=248;p.motion.enter("idle",p.motion.start)
        p.motion.rng.seed(4)
        p.motion.first=False;p.state.data.update(toy_auto=False,live_rig=False,lifelike_motion=False)
        return p
    def test_real_pet_executes_multihop_and_records_visit(self):
        p=self.configure();t=p.motion.start+1;g=mapping(p.world)
        goal=next(x for x in g.points if x.window==2 and x.id in g.routes())
        p.route=Journey(goal_for(g,goal),t,p.interaction_id)
        for i in range(1,1400):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if p.route is None and not p.world.flight:break
        self.assertEqual(p.world.support.id,2)
        self.assertEqual(sum(p.state.data["explore_visits"]),1)
        self.assertEqual(p.motion.clip,"sit")
    def test_autonomous_exploration_starts_without_command(self):
        p=self.configure();t=p.motion.start+1
        p.world.next_explore=0
        with patch("pet.time.monotonic",return_value=t):p.step()
        self.assertIsInstance(p.route,Journey)
    def test_focus_cancels_and_pet_marks_favourite(self):
        p=self.configure();t=p.motion.start+1
        with patch("pet.time.monotonic",return_value=t):self.assertIn("explore",p.command("explore now"))
        self.assertIsInstance(p.route,Journey)
        p.focus(25);self.assertIsNone(p.route)
        p.perform("pet");self.assertEqual(sum(p.state.data["explore_favorites"]),1)
    def test_toggle_classic_mode_and_blocked_explore(self):
        p=self.configure()
        self.assertIn("disabled",p.command("intelligent off"))
        self.assertIn("Wait",p.command("explore now"))
        self.assertIn("enabled",p.command("intelligent on"))
        p.state.data["energy"]=20;self.assertIn("Wait",p.command("explore now"))
