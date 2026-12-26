import copy
import os
import random
import subprocess
import unittest
from unittest.mock import patch
from brain import DEFAULT
from desktop_icons import IconReader, perches, sanitize, _SCRIPT
from desktop_world import World, WindowRect, IconPerch
from icon_explore import plan, IconTrip, arc_clear, center
from intelligent_explore import mapping
import test_controls

WORK=(0,0,1600,950)
RAW=[(300,800,396,890),(360,650,456,740),(420,500,516,590)]
def fresh():
    w=World(WORK,300,946)
    w.sync(WORK,perches(RAW,WORK,[]),0)
    return w

class IconGeometryTests(unittest.TestCase):
    def test_filters_occlusion_bounds_and_bad_input(self):
        raw=RAW+[(5,800,100,890),(600,800,630,850),(600,float('nan'),700,850),(1,2,3),('x',1,2,3)]
        self.assertEqual(len(perches(raw,WORK,[])),3)
        cover=WindowRect(1,250,675,410,920)
        self.assertLess(len(perches(raw,WORK,[cover])),3)
        self.assertEqual(sanitize([RAW[0]]*100), (RAW[0],))
    def test_anonymous_cache_disable_and_stale(self):
        rd=IconReader(lambda:RAW,supported=True)
        with patch('desktop_icons.threading.Thread') as t:
            self.assertEqual(rd.scan(0,WORK,[],True),[])
            t.return_value.start.assert_called_once()
            rd.results.put((rd.generation,tuple(RAW)))
            self.assertEqual(len(rd.scan(1,WORK,[],True)),3)
            self.assertEqual(rd.scan(11,WORK,[],True),[])
            self.assertEqual(rd.scan(12,WORK,[],False),[])
            rd.results.put((rd.generation-1,tuple(RAW)))
            self.assertEqual(rd.scan(13,WORK,[],True),[])
    @unittest.skipUnless(os.name=='nt','Windows PowerShell parser only')
    def test_icon_reader_script_syntax(self):
        import base64
        source=_SCRIPT.replace('HANDLE','1').replace("'","''")
        cmd="$tokens=$null;$errors=$null;[void][System.Management.Automation.Language.Parser]::ParseInput('"+source+"',[ref]$tokens,[ref]$errors);if($errors.Count){$errors|Out-String|Write-Output;exit 1}"
        p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(cmd.encode('utf-16-le')).decode()],capture_output=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stdout.decode(errors='replace'))

class IconPhysicsTests(unittest.TestCase):
    def setUp(self):
        self.w=fresh();self.d=copy.deepcopy(DEFAULT);self.d.update(energy=100,fullness=100)
    def test_reversible_three_icon_trip(self):
        w=self.w;choice=plan(w,[],self.d,random.Random(4));self.assertIsNotNone(choice)
        self.assertEqual(len(choice[2]),3)
        j=IconTrip(choice,w,0,0);seen=[]
        for i in range(1,1400):
            now=i/60
            if w.flight:
                w.step(now)
                if w.landed:j.landed(now,w);seen.append(w.support)
                continue
            action,wp=j.next(w,self.d,random.Random(1),now,0,[])
            if action=='walk':w.walk(j.limit_walk(w,3 if wp.x>w.x else -3))
            elif action=='jump':
                self.assertTrue(w.jump(now,wp.surface,wp.x));j.launched(0)
            elif action=='arrived':break
            elif action=='abort':self.fail('journey aborted')
        self.assertEqual(seen,list(choice[2])+list(reversed(choice[2][:-1]))+[w.ground])
        self.assertTrue(j.completed_high)
    def test_no_route_if_tired_or_blocked_or_too_high(self):
        self.d['energy']=64;self.assertIsNone(plan(self.w,[],self.d,random.Random(1)))
        self.d['energy']=100
        self.assertIsNone(plan(self.w,[WindowRect(1,10,600,900,950)],self.d,random.Random(1)))
        self.w.sync(WORK,perches(RAW[1:],WORK,[]),0)
        self.assertIsNone(plan(self.w,[],self.d,random.Random(1)))
    def test_icon_not_ordinary_surface_and_removed_midflight(self):
        w=self.w;pad=w.surfaces[1]
        self.assertFalse(any(isinstance(p,IconPerch) for p,x in w.targets()))
        self.assertFalse(any(isinstance(p,IconPerch) for p in mapping(w).surfaces))
        self.assertTrue(w.jump(0,pad,center(pad)));w.step(.2);w.sync(WORK,[],.2)
        for i in range(13,200):
            w.step(i/60)
            if w.landed:break
        self.assertEqual(w.support,w.ground)
    def test_icon_not_caught_in_unplanned_drop(self):
        w=self.w;pad=w.surfaces[1]
        w.release(0,center(pad),pad.top)
        self.assertIsNotNone(w.flight)
        for i in range(1,180):
            w.step(i/60)
            if w.landed:break
        self.assertEqual(w.support,w.ground)
    def test_return_itinerary_rechecked_when_geometry_changes(self):
        w=self.w;choice=plan(w,[],self.d,random.Random(4));j=IconTrip(choice,w,0,0)
        w.x=choice[1]
        self.assertEqual(j.next(w,self.d,random.Random(),0,0,[])[0],'prepare')
        # Obstruction of a later high hop, not the next low jump.
        high=WindowRect(1,350,250,650,380)
        self.assertTrue(arc_clear(w,[high],w.x,w.y,center(choice[2][0]),choice[2][0]))
        self.assertEqual(j.next(w,self.d,random.Random(),.5,0,[high])[0],'abort')
    def test_revalidate_before_hop(self):
        w=self.w;choice=plan(w,[],self.d,random.Random(4));j=IconTrip(choice,w,0,0)
        w.x=choice[1]
        self.assertEqual(j.next(w,self.d,random.Random(),0,0,[])[0],'prepare')
        self.assertEqual(j.next(w,self.d,random.Random(),.5,0,[WindowRect(1,10,700,900,950)])[0],'abort')

class PetIconTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def configure(self):
        p=self.obj;self.stub('pet.rect_workarea',return_value=WORK)
        p.x0,p.y0,p.x1,p.y1=WORK
        p.windows.ok=True;p.windows.scan=lambda *a,**kw:[]
        p.icons.supported=True
        p.icons.scan=lambda now,work,rects,enabled:perches(RAW,work,rects) if enabled else []
        p.command('desktop on');p.command('icons on')
        t=p.motion.start+1;p.world.x=300;p.x=148
        p.motion.enter('idle',t);p.motion.first=False;p.motion.rng.seed(4)
        p.state.data.update(energy=100,fullness=100,toy_auto=False,live_rig=False,lifelike_motion=False,edge_climb=False)
        p.icon_due=0;p.world.next_explore=0
        return p,t
    def test_automatic_round_trip_real_scheduler(self):
        p,t=self.configure();seen=[];frames=set();last=None
        for i in range(1,1800):
            now=t+i/30
            with patch('pet.time.monotonic',return_value=now):p.step()
            if p.world.support and p.world.support!=last:
                last=p.world.support;seen.append(last)
            if p.last_stamp and p.last_stamp[0]=='jump':frames.add(p.last_stamp[1])
            if seen and any(isinstance(q,IconPerch) for q in seen) and p.route is None and p.world.support==p.world.ground:break
        self.assertEqual([q.top for q in seen if isinstance(q,IconPerch)],[800,650,500,650,800])
        self.assertEqual(p.world.support,p.world.ground)
        self.assertGreater(len(frames),35)
        self.assertEqual(sum(p.state.data['explore_visits']),2)
    def test_disable_while_on_icon_releases_support(self):
        p,t=self.configure()
        for i in range(1,600):
            with patch('pet.time.monotonic',return_value=t+i/30):p.step()
            if isinstance(p.world.support,IconPerch):break
        self.assertIsInstance(p.world.support,IconPerch)
        with patch('pet.time.monotonic',return_value=t+i/30):p.command('icons off')
        for k in range(1,180):
            with patch('pet.time.monotonic',return_value=t+(i+k)/30):p.step()
            if p.world.support==p.world.ground:break
        self.assertEqual(p.world.support,p.world.ground)
        self.assertIsNone(p.route)
