"""Head orientation and cursor tracking tests without a GUI display."""
import struct,unittest,random
from gaze import Gaze, PATCHES, patch_info, mirrored_box, display_clip
from motion import Motion, CLIPS, ART
from brain import DEFAULT

class AwarenessTests(unittest.TestCase):
    def test_gaze_directions_and_reset(self):
        g=Gaze()
        for i in range(12): g.step(i*.1,500,-500)
        self.assertEqual(g.keys,(1,-1))
        for i in range(12,24):g.step(i*.1,-500,500)
        self.assertEqual(g.keys,(-1,1))
        self.assertEqual(g.step(2.5,enabled=False),(0,0))
        self.assertEqual(g.step(2.6,0,0),(0,0))

    def test_patch_dimensions(self):
        self.assertGreater(sum(len(k) for f in PATCHES.values() for k in f.values()),500)
        for clip,frames in PATCHES.items():
            for frame,variants in frames.items():
                self.assertLess(int(frame),CLIPS[clip]['n'])
                for key,box in variants.items():
                    x,y,w,h=box
                    self.assertTrue(0<=x<x+w<=304 and 0<=y<y+h<=240)
                    p=ART/'gaze'/clip/frame/(key+'.png')
                    self.assertEqual(struct.unpack('>II',p.read_bytes()[16:24]),(w,h))
                    self.assertEqual(mirrored_box(box,-1)[0],304-x-w)
        self.assertIsNone(patch_info('sleep',12,1,0))
        self.assertIsNone(patch_info('sit',25,0,0))

    def test_view_cycle_and_sleep(self):
        m=Motion(0,random.Random(1));d=dict(DEFAULT)
        seen=[]
        for i in range(3):
            m.enter('idle',i*60)
            m.request('sit',i*60)
            key,*_=m.advance(i*60+2,d,12,(500,600))
            seen.append(display_clip(m,key))
        self.assertEqual(seen,['sit_front','sit_three','sit'])
        self.assertNotIn('roll',CLIPS)
        for clip in seen:
            self.assertEqual(CLIPS[clip],CLIPS['sit'])

if __name__=='__main__': unittest.main()
