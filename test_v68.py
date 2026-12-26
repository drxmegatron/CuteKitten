import json, random, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from companion import parse_plan, validate_plan, Attention, study_request, suggested_plan
from motion import Motion,TRAVEL
from brain import DEFAULT, PetState, local_ai
from gaze import Gaze
import test_controls

class Plans(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_plan("Ginger, please play then groom then sit!"),["play","groom","sit"])
        self.assertEqual(parse_plan("Cute Kitten, please play then groom then sit!"),["play","groom","sit"])
        self.assertIsNone(parse_plan("sleep then run"))
        self.assertIsNone(parse_plan("remember to walk, then feed"))
        self.assertIsNone(parse_plan("walk then open browser"))
        self.assertIsNone(validate_plan({"actions":["walk"]}))
        self.assertIsNone(validate_plan(["run","run"]))
        self.assertIsNone(validate_plan(["run",{"cmd":"evil"}]))
    def test_plan_from_sleep_sit_idle_and_interrupt(self):
        for initial in ("sleep","sit","idle"):
            m=Motion(0,random.Random(15));d=dict(DEFAULT)
            if initial=="sleep":m.enter("sleep",0)
            elif initial=="sit":
                m.request("sit",0)
                for i in range(100):m.advance(i/20,d,12,(700,700))
            self.assertTrue(m.plan(["play","groom","sit"],5))
            seen=[]
            for i in range(1200):
                k,*_=m.advance(5+i/20,d,12,(700,700))
                if not seen or k!=seen[-1]:seen.append(k)
            self.assertLess(seen.index("play"),seen.index("groom"))
            self.assertLess(seen.index("groom"),seen.index("sit",seen.index("groom")))
        m=Motion(0);m.plan(["play","groom","sit"],0);m.request("feed",1)
        self.assertEqual(m.sequence,[]);self.assertFalse(m.user_plan)
    def test_sleep_ending(self):
        m=Motion(0,random.Random(4));d=dict(DEFAULT)
        m.plan(["stretch","sleep"],0)
        seen={m.advance(i/10,d,12,(700,700))[0] for i in range(350)}
        self.assertIn("sleep",seen)
    def test_study_interrupt_plan(self):
        m=Motion(0);d=dict(DEFAULT)
        m.plan(["walk","run","sit"],0)
        for i in range(1,300):
            a,f,dx,dy,delay=m.advance(i/10,d,12,(700,700),True,study=True)
            self.assertNotIn(a,TRAVEL)
            self.assertEqual((dx,dy),(0,0))
        self.assertEqual(m.sequence,[])
    def test_attention_cooldown_and_gaze(self):
        a=Attention()
        self.assertFalse(a.update(0,25,0,True))
        self.assertTrue(a.update(.5,25,0,True))
        self.assertFalse(a.update(1,35,0,True))
        self.assertFalse(a.update(2,60,0,False))
        g=Gaze()
        for i in range(20):g.step(i/10,300,-300)
        self.assertEqual(g.keys,(1,-1))
        for i in range(20,140):g.step(i/10,300,-300)
        self.assertEqual(g.keys,(0,0))
    def test_suggestions(self):
        self.assertEqual(suggested_plan(dict(DEFAULT,energy=20)),["stretch","sleep"])
        self.assertNotIn("walk",suggested_plan(dict(DEFAULT,roam=False)))
    def test_memory_upgrade(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"memory.json";p.write_text(json.dumps({"notes":["old note"],"pets":12}))
            state=PetState(p)
            self.assertEqual(state.data["notes"],["old note"])
            self.assertEqual(state.data["pets"],12)
            self.assertEqual(state.data["focus_minutes"],0)
            state.data["focus_minutes"]=35;state.save()
            self.assertEqual(PetState(p).data["focus_minutes"],35)
    def test_model_plan_request(self):
        opener=MagicMock()
        def response(data):
            r=MagicMock();r.__enter__.return_value.read.return_value=json.dumps(data).encode();return r
        opener.open.side_effect=[response({"models":[{"name":"test:1b"}]}),response({"message":{"content":"[\"groom\",\"sit\"]"}})]
        with patch("brain.urllib.request.build_opener",return_value=opener):
            output=local_ai("choose", "Mo", [], model="test:1b", plan=True)
        self.assertEqual(validate_plan(json.loads(output)),["groom","sit"])
        body=json.loads(opener.open.call_args_list[1].args[0].data)
        self.assertEqual(body["model"],"test:1b");self.assertIn("JSON array",body["messages"][0]["content"])
        self.assertEqual(body["keep_alive"],"0s")
    def test_study_parser(self):
        self.assertEqual(study_request("study for 45 minutes"),45)
        self.assertEqual(study_request("focus 100"),90)
        self.assertIsNone(study_request("I need to study soon"))
# Reuse mock GUI harness but do not rediscover its inherited tests.
class NewControls(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def test_plan_commands(self):
        p=self.obj
        self.assertIn("I'll play",p.command("play then groom then sit"))
        self.assertEqual(p.motion.sequence,["groom","sit"])
        p.command("feed");self.assertEqual(p.motion.sequence,[])
        self.assertIsNone(p.command("remember to play then groom"))
    def test_focus_and_break(self):
        p=self.obj
        p.command("set break 3")
        self.assertIn("1 minute",p.command("study 1"))
        end=p.focus_end
        self.assertIn("break",p.command("play"))
        with patch("pet.time.monotonic",return_value=end+.1):p.step()
        self.assertIsNone(p.focus_end)
        self.assertEqual(p.state.data["focus_minutes"],1)
        self.assertEqual(p.state.data["focus_sessions"],1)
        self.assertAlmostEqual(p.break_end-end,180.1)
        with patch("pet.time.monotonic",return_value=p.break_end+.1):p.step()
        self.assertIsNone(p.break_end)
        self.assertEqual(p.state.data["focus_sessions"],1)
    def test_ai_plan_validation_and_stale(self):
        p=self.obj;p.state.data["ai"]=True
        token=p.interaction_id
        p.results.put(("AI choose activity",'["groom","sit"]',True,True,token))
        p.step();self.assertEqual(p.motion.clip,"groom")
        p.command("feed")
        p.results.put(("AI choose activity",'["walk","run"]',True,True,token))
        p.step();self.assertEqual(p.motion.clip,"feed")
        p.focus(25)
        p.results.put(("AI choose activity",'["run","sit"]',True,True,p.interaction_id))
        p.step();self.assertNotIn(p.motion.clip,TRAVEL)
if __name__=="__main__":unittest.main()
