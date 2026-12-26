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

class WindowAdventureTests(unittest.TestCase):
    def setUp(self):
        from desktop_world import WindowRect,surfaces_from_rects
        self.rect=WindowRect(21,500,651,1100,950)
        self.rects=[self.rect]
        self.w=World(WORK,352,946);self.w.sync(WORK,surfaces_from_rects(self.rects,WORK),0)
        self.d=data();self.d.update(energy=90,fullness=90)
    def test_safe_climb_with_verified_return_and_energy_gate(self):
        from intelligent_explore import choose_window_climb
        from edge_climb import jump_plans_from
        plan=choose_window_climb(self.w,self.rects,self.d,random.Random(4))
        self.assertIsNotNone(plan)
        self.assertEqual(plan[1],self.rect)
        self.assertTrue(jump_plans_from(self.w,self.rects,plan[2],plan[5]+plan[3]*303))
        self.d["energy"]=64
        self.assertIsNone(choose_window_climb(self.w,self.rects,self.d,random.Random(4)))
        self.d.update(energy=90,fullness=44)
        self.assertIsNone(choose_window_climb(self.w,self.rects,self.d,random.Random(4)))
    def test_no_automatic_climb_without_return_path_or_far_approach(self):
        from desktop_world import WindowRect,surfaces_from_rects
        from intelligent_explore import choose_window_climb
        # Top close to the upper screen bound, safe ascent but insufficient
        # jump apex clearance. Use taller work area to make a reachable climb.
        work=(0,0,1600,700);rect=WindowRect(21,500,300,1100,700)
        w=World(work,352,696);w.sync(work,surfaces_from_rects([rect],work),0)
        from edge_climb import ledge_plan
        self.assertIsNotNone(ledge_plan(w,[rect]))
        self.assertIsNone(choose_window_climb(w,[rect],self.d,random.Random(4)))
        self.w.x= self.w.ground.hi # far from left; right is close instead
        far=WindowRect(22,400,651,740,950)
        self.assertIsNone(choose_window_climb(self.w,[far],self.d,random.Random(4)))
    def test_return_path_is_revalidated_when_window_geometry_changes(self):
        from edge_climb import EdgeClimber
        from desktop_world import WindowRect
        from test_edge_climb import Worker
        c=EdgeClimber(0,Worker)
        self.assertTrue(c.start_ledge(self.w,self.rects,1,0,3,autonomous=True))
        # Small obstruction in the extra jump apex headroom, not climb corridor.
        obstruction=WindowRect(25,200,322,1500,350)
        self.assertFalse(c.valid(self.w,[self.rect,obstruction],3,.1))
    def test_novelty_can_prefer_less_visited_safe_window(self):
        from desktop_world import WindowRect,surfaces_from_rects
        from intelligent_explore import choose_window_climb
        work=(0,0,2300,1000);rects=[WindowRect(1,310,700,750,1000),WindowRect(2,1300,700,1770,1000)]
        w=World(work,1025,996);w.sync(work,surfaces_from_rects(rects,work),0)
        a=choose_window_climb(w,rects,self.d,random.Random(1));self.assertIsNotNone(a)
        z=zone(work,a[5]+a[3]*303,a[2].top)
        self.d["explore_visits"][z]=30
        b=choose_window_climb(w,rects,self.d,random.Random(1))
        self.assertIsNotNone(b);self.assertNotEqual(a[1].id,b[1].id)

class PetWindowAdventureTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self):
        from test_edge_climb import PetClimbTests
        from desktop_world import WindowRect,surfaces_from_rects
        p=PetClimbTests.configure(self)
        rect=WindowRect(21,500,651,1100,950)
        p.windows.rects=[rect];p.windows.scan=lambda *a,**kw:surfaces_from_rects(p.windows.rects,WORK)
        t=p.motion.start+1;p.world.sync(WORK,p.windows.scan(),t)
        p.world.x=352;p.x=200
        p.motion.enter("idle",t);p.motion.first=False;p.motion.rng.seed(4)
        p.state.data.update(energy=100,fullness=100,desktop_explore=True,intelligent_explore=True)
        p.climb.window_due=0;p.world.next_explore=0
        return p,t
    def run_active(self,p,t):
        for i in range(1,1000):
            with patch("pet.time.monotonic",return_value=t+i/30):p.step()
            if not p.climb_active():return t+i/30
        self.fail("window adventure did not finish")
    def test_autonomous_climb_dwell_and_return_without_command(self):
        from test_edge_climb import Worker
        p,t=self.configure();p.climb.factory=Worker
        climbed=None;launched=None;landed=None;earliest_return=None
        # Advance the actual Pet scheduler; no forced idle, no commands, and
        # no manually shortened dwell. Mock only the worker PNG transport.
        for i in range(1,5400):
            now=t+i/30
            with patch("pet.time.monotonic",return_value=now):p.step()
            s=p.climb.active
            if s:
                self.assertTrue(s.autonomous)
                if s.style=="ledgejump" and launched is None:launched=now
            if climbed is None and p.world.support and p.world.support.id==21 and not s:
                climbed=now;earliest_return=p.world.next_explore
                self.assertEqual(sum(p.state.data["explore_visits"]),1)
                self.assertGreaterEqual(earliest_return,now+34)
            if climbed is not None and p.world.support and p.world.support.id==0 and not s:
                landed=now;break
        self.assertIsNotNone(climbed);self.assertIsNotNone(launched);self.assertIsNotNone(landed)
        self.assertGreaterEqual(launched,earliest_return-1e-6)
        self.assertEqual(sum(p.state.data["explore_visits"]),2)
        self.assertGreaterEqual(p.climb.window_due,landed+119)
    def test_autonomous_toggle_cancels_and_cooldown_prevents_repeat(self):
        p,t=self.configure()
        p.climb.window_due=t+100
        # No experimental adventure even though the normal route planner may run.
        with patch("pet.time.monotonic",return_value=t):p.step()
        self.assertFalse(p.climb_active())
        p.route=None;p.motion.enter("idle",t+1);p.climb.window_due=0;p.world.next_explore=0
        with patch("pet.time.monotonic",return_value=t+1):p.step()
        self.assertTrue(p.climb_active())
        with patch("pet.time.monotonic",return_value=t+2):p.command("explore off")
        self.assertFalse(p.climb_active())
        self.assertGreaterEqual(p.climb.window_due,t+96)
