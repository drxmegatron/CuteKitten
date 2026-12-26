import itertools
import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
import zipfile

from brain import DEFAULT
from lifelike import MotionPack,LifelikePlayer,Frame,Story,PACK
from motion import Motion,W
from pet import Pet,H
from desktop_world import World

def fixture():
    f=tuple(Frame(x,"observe",True) for x in (0,50,100))
    p=MagicMock()
    p.stories={"curious":Story(2,f),"playful":Story(2,f),
               "relaxed":Story(2,tuple(Frame(0,"observe",True) for _ in f))}
    return p

class RuntimeTests(unittest.TestCase):
    def player(self):
        return LifelikePlayer(0,fixture(),random.Random(5))

    def test_opt_in_disabled_by_default(self):
        self.assertFalse(DEFAULT["lifelike_motion"])

    def test_full_path_and_mirrored_travel(self):
        for x,sign in [(0,1),(200,-1)]:
            p=self.player();p.demo=True
            self.assertTrue(p.start(0,DEFAULT,x,0,200,-sign,0))
            f=p.step(1,0,200,0)
            self.assertEqual(f.direction,sign)
            self.assertTrue(0<=f.x<=200)
            end=p.step(4,0,200,0)
            self.assertTrue(end.done)
            self.assertEqual(end.x,x+100*sign)
            self.assertIsNone(p.active)
            self.assertGreater(p.due,60)

    def test_narrow_space_uses_stationary_routine(self):
        p=self.player();p.demo=True
        self.assertTrue(p.start(0,DEFAULT,10,0,20,1,0))
        self.assertEqual(p.active[0],"relaxed")

    def test_safety_token_and_bounds_cancel(self):
        for lo,hi,token in [(0,200,1),(0,80,0)]:
            p=self.player();p.demo=True;p.start(0,DEFAULT,0,0,200,1,0)
            self.assertIsNone(p.step(.5,lo,hi,token));self.assertIsNone(p.active)

    def test_hungry_tired_and_cooldown(self):
        for data in (dict(DEFAULT,energy=29),dict(DEFAULT,fullness=29)):
            p=self.player();p.demo=True
            self.assertFalse(p.start(0,data,0,0,200,1,0))
        p=self.player()
        self.assertFalse(p.start(5,DEFAULT,0,0,200,1,0))
        p.demo=True
        self.assertTrue(p.start(5,dict(DEFAULT,energy=40),0,0,200,1,0))
        self.assertEqual(p.active[0],"relaxed")

    def test_bad_zip_rejected_without_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.zip"
            with zipfile.ZipFile(path,"w") as z:z.writestr("../escape","oops")
            p=MotionPack(path)
            with self.assertRaises((ValueError,KeyError)):p.open()
            self.assertIsNone(p.archive)

    def fake_pet(self):
        p=Pet.__new__(Pet)
        p.lifelike=self.player();p.lifelike.demo=True
        p.motion=Motion(0);p.motion.direction=1
        p.state=NS(data=dict(DEFAULT,lifelike_motion=True))
        p.x0,p.y0,p.x1,p.y1=0,0,1000,800
        p.x,p.y=200,800-H
        p.world=None;p.drag=None;p.dragged=False;p.focus_end=None
        p.toy=p.toy_pending=p.route=None;p.interaction_id=0
        p.last_stamp=None;p.last_eye_stamp=("idle",);p.eye_photo=None
        p.root=MagicMock();p.canvas=MagicMock();p.sprite=1;p.eye_sprite=2
        p.bound=MagicMock();p.position=MagicMock()
        p.lifelike.pack.png.return_value=b"fake image"
        return p

    @patch("pet.tk.PhotoImage")
    def test_runtime_displays_paired_frame_and_root_then_releases(self,photo):
        p=self.fake_pet();d=p.state.data
        self.assertIsNotNone(p.lifelike_tick(0,d,None,None))
        self.assertEqual(p.last_stamp,("lifelike_curious",0,1))
        self.assertEqual(p.x,200)
        self.assertIsNone(p.last_eye_stamp)
        self.assertIsNotNone(p.lifelike_tick(1.2,d,None,None))
        self.assertEqual(p.x,250)
        self.assertIsNotNone(p.lifelike_tick(3,d,None,None))
        self.assertEqual(p.x,300);self.assertIsNone(p.lifelike.active)
        self.assertEqual(p.motion.clip,"idle")
        self.assertLess(d["energy"],DEFAULT["energy"])

    @patch("pet.tk.PhotoImage")
    def test_runtime_priorities(self,photo):
        for field,value in [("drag",(0,0,0,0)),("focus_end",100),("toy",object()),("route",(1,2,3))]:
            p=self.fake_pet();d=p.state.data
            p.lifelike_tick(0,d,None,None);setattr(p,field,value)
            self.assertIsNone(p.lifelike_tick(.1,d,None,None));self.assertIsNone(p.lifelike.active)
        for field,value in [("quiet",True),("roam",False),("coat","pink"),("lifelike_motion",False)]:
            p=self.fake_pet();d=p.state.data
            p.lifelike_tick(0,d,None,None);d[field]=value
            self.assertIsNone(p.lifelike_tick(.1,d,None,None));self.assertIsNone(p.lifelike.active)

    @patch("pet.tk.PhotoImage")
    def test_world_ground_updates_and_ledge_excluded(self,photo):
        p=self.fake_pet();d=p.state.data
        p.world=World((0,0,1000,800),p.x+152,796)
        p.lifelike_tick(0,d,None,None);p.lifelike_tick(1.2,d,None,None)
        self.assertEqual(p.world.x,p.x+152)
        p.world.support=NS(id=7,lo=0,hi=1000)
        self.assertIsNone(p.lifelike_tick(1.3,d,None,None));self.assertIsNone(p.lifelike.active)

    @patch("pet.tk.PhotoImage",side_effect=RuntimeError("decode failed"))
    def test_image_failure_returns_original_without_displacement(self,photo):
        p=self.fake_pet();d=p.state.data
        self.assertIsNone(p.lifelike_tick(0,d,None,None));self.assertEqual(p.x,200)
        self.assertFalse(d["lifelike_motion"]);self.assertIsNone(p.lifelike.active)

    @unittest.skipUnless(PACK.is_file(),"Optional generated pack not installed")
    def test_actual_pack_pixels_endpoints_and_all_trajectories(self):
        p=MotionPack();p.open()
        try:
            original=(PACK.parent/"art/idle/0.png").read_bytes()
            for mood,story in p.stories.items():
                self.assertEqual(p.png(mood,0),original)
                self.assertEqual(p.png(mood,len(story.frames)-1),original)
                for i,f in enumerate(story.frames):
                    self.assertTrue(p.png(mood,i).startswith(b"\x89PNG"))
                for sign in (-1,1):
                    player=LifelikePlayer(0,p,random.Random(8));player.active=(mood,sign,300,0,1,0)
                    for i in range(len(story.frames)):
                        t=i*story.duration/(len(story.frames)-1)
                        fr=player.step(t,0,600,0)
                        self.assertAlmostEqual(fr.x,300+sign*story.frames[i].x)
                    self.assertIsNone(player.active)
        finally:p.close()

if __name__=="__main__":unittest.main()
