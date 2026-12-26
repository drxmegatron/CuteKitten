import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from brain import PetState, MODEL, local_ai, NoRedirect, PET_NAME
from types import SimpleNamespace
from pet import Pet

class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"memory.json"
        self.pet=PetState(self.path)

    def test_relaunch(self):
        self.pet.action("feed")
        self.pet.action("pet")
        self.pet.reply("remember Revision starts tomorrow")
        self.pet.reply("call me Mo")
        self.pet.save()
        restored=PetState(self.path)
        self.assertEqual(restored.data["owner"],"Mo")
        self.assertTrue("Revision starts tomorrow" in restored.reply("memory"))
        self.assertEqual(restored.data["meals"],1)
        self.assertEqual(restored.data["pets"],1)

    def test_mood_and_bounds(self):
        for _ in range(100):
            self.pet.action("play")
        self.assertEqual(self.pet.data["energy"],0)
        self.assertEqual(self.pet.mood,"sleepy")
        for _ in range(100):
            self.pet.action("sleep")
            self.pet.action("feed")
        self.assertEqual(self.pet.data["energy"],100)
        self.assertEqual(self.pet.data["fullness"],100)
        self.assertEqual(self.pet.mood,"happy")

    def test_upgrade_preserves_memory(self):
        self.path.write_text(json.dumps({"name":"Mini Megatron","owner":"Example","notes":["study"],"pets":19}))
        restored=PetState(self.path)
        self.assertEqual(restored.data["name"],"Cute Kitten")
        self.assertEqual(restored.data["notes"],["study"])
        self.assertEqual(restored.data["pets"],19)

    def test_rename_existing_ginger_preserves_progress(self):
        self.path.write_text(json.dumps({"name":"Ginger","owner":"Mansoor","notes":["study"],"pets":18,"fullness":56,"ai":True,"ai_model":"llama3.2:3b","edge_climb":True}))
        state=PetState(self.path)
        self.assertEqual(state.data["name"], PET_NAME)
        self.assertEqual(state.data["owner"], "Mansoor")
        self.assertEqual(state.data["fullness"], 56)
        self.assertEqual(state.data["pets"], 18)
        self.assertEqual(state.data["notes"], ["study"])
        self.assertTrue(state.data["ai"])
        self.assertTrue(state.data["edge_climb"])
        state.save()
        self.assertEqual(PetState(self.path).data["name"], PET_NAME)
        self.assertIn(PET_NAME, state.reply("What is your name?"))

    def test_corrupt(self):
        self.path.write_text("bad json")
        self.assertEqual(PetState(self.path).data["energy"],85)

    def test_minute(self):
        self.pet.minute(False)
        self.assertEqual(self.pet.data["energy"],84)
        self.pet.minute(True)
        self.assertEqual(self.pet.data["energy"],87)

class LocalAITests(unittest.TestCase):
    def test_local_request(self):
        def reply(data):
            response=MagicMock()
            response.__enter__.return_value.read.return_value=json.dumps(data).encode()
            return response
        opener=MagicMock()
        opener.open.side_effect=[reply({"models":[{"name":MODEL}]}),reply({"message":{"content":" Hi! "}})]
        with patch("brain.urllib.request.build_opener",return_value=opener):
            self.assertEqual(local_ai("hi","Mo",[]),"Hi!")
        self.assertEqual(opener.open.call_args_list[0].args[0],"http://127.0.0.1:11434/api/tags")
        req=opener.open.call_args_list[1].args[0]
        self.assertEqual(req.full_url,"http://127.0.0.1:11434/api/chat")
        body=json.loads(req.data)
        self.assertEqual(body["model"],MODEL)
        self.assertIn("You are Cute Kitten,",body["messages"][0]["content"])
        self.assertEqual(body["keep_alive"],"0s")
        self.assertFalse(body["stream"])

    def test_missing_model(self):
        opener=MagicMock()
        opener.open.return_value.__enter__.return_value.read.return_value=b'{"models":[]}'
        with patch("brain.urllib.request.build_opener",return_value=opener):
            with self.assertRaises(RuntimeError):
                local_ai("hi","Mo",[])
        self.assertEqual(opener.open.call_count,1)

    def test_redirect_blocked(self):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None,None,302,"",{}, "https://example.com")

from motion import Motion, CLIPS, ART
from brain import DEFAULT
from support import session
import random
import struct
import zlib

class MotionTests(unittest.TestCase):
    def setUp(self):
        self.m=Motion(0,random.Random(10))
        self.d=dict(DEFAULT)

    def step(self,t,blocked=False,cursor=None):
        return self.m.advance(t,self.d,13,(0,1200),blocked,cursor)

    def test_sleep_then_pet(self):
        self.m.request("sleep",0)
        self.assertEqual(self.step(6.01)[0],"sleep")
        self.assertEqual(self.step(607)[0],"sleep")
        self.m.request("pet",607)
        self.assertEqual(self.step(607.1)[0],"wake")
        self.assertEqual(self.step(610.7)[0],"pet")
        self.assertEqual(self.step(613)[0],"idle")

    def test_interrupted_sleep(self):
        self.m.request("sleep",0)
        _,i,*_=self.step(1.9)
        self.m.request("wake",1.9)
        self.assertLessEqual(abs(self.step(1.9)[1]-i),1)
        self.assertEqual(self.step(3.81)[0],"idle")

    def test_auto_sleep(self):
        self.d["energy"]=8
        self.assertEqual(self.step(9)[0],"bed")
        self.assertEqual(self.step(20)[0],"sleep")
        self.assertEqual(self.step(220)[0],"wake")

    def test_chase_and_focus(self):
        self.m.request("chase",1)
        self.assertGreater(self.step(1.1,False,(300,40))[2],0)
        self.assertEqual(self.step(1.5,True)[0],"idle")
        self.assertEqual(self.m.chase_end,0)
        for i in range(2,1510):
            self.assertEqual(self.step(i,True)[2:4],(0,0))

    def test_stride(self):
        self.m.request("walk",0)
        dx=sum(self.step(i/30)[2] for i in range(145))
        self.assertAlmostEqual(dx,-4*118.2*.58,delta=.2)

    def test_day(self):
        for i in range(86400):
            if i%1721==0:
                self.m.request("feed",i)
            if i%1081==0:
                self.m.request("pet",i)
            if i%899==0:
                self.m.request("chase",i)
            clip,f,x,y,d=self.m.advance(i,self.d,(i//3600)%24,(400,400),i%300<90,(200,20))
            self.assertTrue(0<=f<CLIPS[clip]["n"])
            self.assertTrue(d>0)

    def test_art(self):
        for name,spec in CLIPS.items():
            for i in range(spec['n']):
                data=(ART/name/f"{i}.png").read_bytes()
                self.assertEqual(struct.unpack(">II",data[16:24]),(304,240))
                self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
                pos=8
                while pos<len(data):
                    n=int.from_bytes(data[pos:pos+4],"big")
                    self.assertEqual(zlib.crc32(data[pos+4:pos+8+n]),int.from_bytes(data[pos+8+n:pos+12+n],"big"))
                    pos+=12+n
                self.assertEqual(data[-8:-4],b"IEND")

    def test_backup(self):
        with tempfile.TemporaryDirectory() as tmp,patch('support.DATA',Path(tmp)):
            old=Path(tmp)/"memory.json"
            old.write_bytes(b'{"owner":"From old version"}')
            session().close()
            old.write_bytes(b'{}')
            session().close()
            self.assertEqual((Path(tmp)/'before-silver-v5.json').read_bytes(),b'{"owner":"From old version"}')

    def test_window_simulated(self):
        with tempfile.TemporaryDirectory() as tmp,patch('pet.tk.Canvas') as cv,patch('pet.tk.PhotoImage'),patch('pet.PetState',return_value=PetState(Path(tmp)/'memory.json')),patch('pet.time.monotonic',return_value=0) as clock:
            root=MagicMock()
            root.winfo_screenwidth.return_value=1920
            root.winfo_screenheight.return_value=1080
            root.winfo_pointerxy.return_value=(0,0)
            cv.return_value.bbox.return_value=(10,4,88,29)
            p=Pet(root)
            p.press(SimpleNamespace(x_root=255,y_root=200))
            p.release(None)
            self.assertEqual(p.state.data['pets'],1)
            p.perform('feed')
            p.perform('play')
            p.chase()
            clock.return_value=1
            p.tick()
            self.assertLess(p.x,1920-304-36)
            p.focus()
            clock.return_value=1501
            p.tick()
            self.assertEqual(p.state.data['focus_sessions'],1)
            p.tick()
            self.assertEqual(p.state.data['focus_sessions'],1)
            p.perform("sleep")
            clock.return_value=1510
            p.tick()
            self.assertEqual(p.last_stamp[0],'sleep')
            p.close()
            self.assertEqual(PetState(p.state.path).data['meals'],1)

if __name__=="__main__":
    unittest.main()
