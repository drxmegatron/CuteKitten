import unittest,math
from types import SimpleNamespace
from unittest.mock import patch
from screen_bounds import TOPS,art_top,top_limit,clamp_top,geometry,TOP_GAP
from desktop_world import World,Surface,WindowRect,surfaces_from_rects,AIR_CLEARANCE,LEDGE_CLEARANCE,FOOT
from motion import CLIPS
from pet import H,W
import test_controls

class EdgeTests(unittest.TestCase):
    def test_every_frame_visible(self):
        for name,frames in TOPS.items():
            for index,top in frames.items():
                stamp=(name,index,1)
                y=clamp_top(-1000,0,900,H,stamp)
                self.assertEqual(y+54+top,TOP_GAP)
                self.assertEqual(clamp_top(10000,0,900,H,stamp),900-H)
        for name,spec in CLIPS.items():
            self.assertEqual(len(TOPS[name]),spec['n'])
    def test_absolute_geometry(self):
        self.assertEqual(geometry(304,294,20,-119),'304x294+20+-119')
        self.assertEqual(geometry(304,294,-20,-119),'304x294+-20+-119')
        self.assertEqual(geometry(304,294,20,600),'304x294+20+600')
    def test_nonzero_workarea_top(self):
        stamp=('idle',0,1)
        self.assertEqual(top_limit(40,stamp)+art_top(stamp),42)
    def test_top_drop_and_high_ledge(self):
        work=(0,0,1600,900)
        ledges=surfaces_from_rects([WindowRect(1,300,245,1200,720)],work)
        self.assertEqual(len(ledges),1)
        w=World(work,800,0);w.sync(work,ledges,0)
        w.release(0,800,100)
        self.assertEqual(w.y,AIR_CLEARANCE)
        self.assertGreater(FOOT,AIR_CLEARANCE)
        for i in range(1,200):
            w.step(i/120)
            self.assertGreaterEqual(w.y,AIR_CLEARANCE)
            if w.landed:break
        self.assertTrue(w.landed);self.assertEqual(w.support.id,1)
        self.assertEqual(w.y,245)
    def test_high_drop_to_ground(self):
        w=World((0,0,1600,900),800,0)
        w.sync(w.work,[],0);w.release(0,800,185)
        self.assertEqual(w.y,185)
        for i in range(1,200):
            w.step(i/120)
            if w.landed:break
        self.assertEqual(w.support.id,0)
        self.assertEqual(w.y,896)

class DragTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def test_drag_to_visible_ceiling(self):
        p=self.obj;p.state.data["toy_auto"]=False
        p.last_stamp=('head643','0_0',1)
        p.x=300;p.y=220
        p.press(SimpleNamespace(x_root=450,y_root=370))
        p.move(SimpleNamespace(x_root=450,y_root=0))
        self.assertEqual(p.y+art_top(p.last_stamp),TOP_GAP)
        self.assertLess(p.y,0)
        p.root.geometry.assert_called_with(geometry(W,H,p.x,p.y))
        p.release(None)
        y=p.y
        self.assertIsNone(p.drag_target_y)
        p.bound()
        self.assertEqual(p.y,y)
    def test_top_drag_uses_next_frame(self):
        p=self.obj;p.dragged=True;p.drag_target_y=-999
        p.bound(('idle',0,1));a=p.y
        p.bound(('jump',36,1));self.assertNotEqual(p.y,a)
        self.assertEqual(p.y+art_top(('jump',36,1)),TOP_GAP)
    def test_no_clip_on_taller_pose(self):
        p=self.obj;p.y=top_limit(0,('idle',0,1))
        p.bound(('jump',36,1))
        self.assertGreaterEqual(p.y+art_top(('jump',36,1)),TOP_GAP)
if __name__=='__main__':unittest.main()
