import json,struct,unittest
from head_motion import HeadMotion,ART,YAW_MIN,YAW_MAX,YAW_STEP,PITCH_MIN,PITCH_MAX,PITCH_STEP

class TwoAxisTests(unittest.TestCase):
    def test_assets_manifest(self):
        manifest=json.loads((ART/'gaze.json').read_text())
        expected={f'{y}_{p}' for y in range(round(YAW_MIN/YAW_STEP),round(YAW_MAX/YAW_STEP)+1)
                  for p in range(round(PITCH_MIN/PITCH_STEP),round(PITCH_MAX/PITCH_STEP)+1)}
        self.assertEqual(set(manifest),expected)
        for key,patches in manifest.items():
            self.assertEqual(struct.unpack('>II',(ART/f'{key}.png').read_bytes()[16:24]),(304,240))
            self.assertGreaterEqual(len(patches),4)
            for gaze,(x,y,w,h) in patches.items():
                self.assertTrue(0<=x<x+w<=304 and 0<=y<y+h<=240)
                self.assertEqual(struct.unpack('>II',(ART/'gaze'/key/f'{gaze}.png').read_bytes()[16:24]),(w,h))
    def test_bounded_yaw_pitch(self):
        m=HeadMotion();poses=[m.update(i/30,1000,1000) for i in range(100)]
        self.assertEqual(poses[-1][:2],(30,20))
        self.assertTrue(all(0<=p[0]<=30 and 0<=p[1]<=20 for p in poses))
        poses=[m.update((100+i)/30,-1000,-1000) for i in range(120)]
        self.assertEqual(poses[-1][:2],(-10,-20))
        self.assertTrue(all(-10<=p[0]<=30 and -20<=p[1]<=20 for p in poses))
        self.assertLessEqual(max(abs(b[0]-a[0]) for a,b in zip(poses,poses[1:])),2)
        self.assertLessEqual(max(abs(b[1]-a[1]) for a,b in zip(poses,poses[1:])),2)
    def test_near_pointer_eyes_only(self):
        m=HeadMotion();target=m.pointer_target(0,35,-25)
        self.assertEqual(target[:2],(0,0));self.assertGreater(target[2],0);self.assertLess(target[3],0)
        poses=[m.update(i/30,*target) for i in range(30)]
        self.assertEqual(poses[-1],(0,0,1,-1))
    def test_far_vertical_and_diagonal(self):
        m=HeadMotion()
        self.assertGreater(m.pointer_target(0,0,-300)[1],35)
        self.assertLess(m.pointer_target(1,0,300)[1],-35)
        a=m.pointer_target(2,300,-300)
        self.assertGreater(a[0],80);self.assertGreater(a[1],35)
        self.assertEqual(m.pointer_target(3,-1000,0)[0],-30)
    def test_attention_fades_and_resets(self):
        m=HeadMotion()
        self.assertGreater(m.pointer_target(0,300,-200)[0],70)
        a=m.pointer_target(10,300,-200);self.assertGreater(a[0],0);self.assertLess(a[0],40)
        self.assertEqual(m.pointer_target(12,300,-200),(0,0,0,0))
        self.assertGreater(m.pointer_target(13,310,-200)[0],70)
    def test_demo_variety(self):
        m=HeadMotion();poses=[m.update(i/30,*m.demo_target(i/30)) for i in range(690)]
        self.assertGreater(len(set(p[:2] for p in poses)),100)
        self.assertTrue(any(p[0]==0 and p[1]==20 for p in poses))
        self.assertTrue(any(p[0]==0 and p[1]==-20 for p in poses))
        self.assertTrue(any(p[0]>10 and p[1]>5 for p in poses))
        self.assertTrue(any(p[0]<0 and p[1]<-5 for p in poses))
        self.assertTrue(any(p[:2]==(0,0) and p[2:] not in [(0,0)] for p in poses))
    def test_eases_and_eye_lead(self):
        m=HeadMotion();m.update(0,0,0)
        m.update(.02,80,40,1,-1)
        self.assertLess(abs(m.yaw_v),50)
        self.assertLess(abs(m.pitch_v),35)
        for i in range(2,11):m.update(i*.02,80,40,1,-1)
        self.assertEqual(m.gaze,(1,-1))
        self.assertLess(m.yaw,30)
        for i in range(11,220):m.update(i*.02,80,40,1,-1)
        self.assertLess(abs(m.yaw_v),.4);self.assertLess(abs(m.pitch_v),.4)
        self.assertEqual((m.yaw,m.pitch),(80,40))
if __name__=='__main__':unittest.main()
