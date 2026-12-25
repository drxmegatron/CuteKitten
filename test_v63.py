import unittest, random
from collections import Counter
from motion import Motion, CLIPS, ART
from gaze import display_frame, PATCHES
from brain import DEFAULT

class LivingPostureTests(unittest.TestCase):
    def tick(self,m,d,t,quiet=False,study=False):
        a,i,dx,dy,delay=m.advance(t,d,12,(800,800),quiet,study=study)
        name,f=display_frame(m,a,i)
        self.assertTrue(0<=f<CLIPS[name]['n'])
        self.assertGreater(delay,0)
        self.assertTrue((ART/name/(str(f)+'.png')).exists())
        return a,name,dx,dy
    def test_full_seated_sequence_all_views(self):
        for view in ('sit_front','sit_three','sit'):
            m=Motion(0,random.Random(42));d=dict(DEFAULT)
            m.next_sit_view=view;m.request('sit',0)
            seen=set()
            for i in range(550):
                a,name,dx,dy=self.tick(m,d,i/20)
                self.assertEqual(a,'sit')
                self.assertEqual((dx,dy),(0,0))
                seen.add(name.rsplit('_',1)[-1])
            self.assertTrue({'look','breathe','groom','wash','yawn'}<=seen,seen)
    def test_manual_groom_stays_seated_and_interrupt(self):
        m=Motion(0,random.Random(42));d=dict(DEFAULT)
        m.request('sit',0)
        for i in range(100):self.tick(m,d,i/20)
        m.request('groom',5)
        for i in range(100,112):a,name,dx,dy=self.tick(m,d,i/20)
        self.assertEqual(a,'sit');self.assertTrue(name.endswith('_groom'))
        m.request('walk',5.6)
        for i in range(112,142):a,name,*_=self.tick(m,d,i/20)
        self.assertEqual(a,'walk')
    def test_sleep_stir_does_not_wake_or_move(self):
        m=Motion(0,random.Random(1));d=dict(DEFAULT)
        m.enter('sleep',0);seen=set()
        for i in range(1600):
            a,name,dx,dy=self.tick(m,d,i/20)
            self.assertEqual(a,'sleep');self.assertEqual((dx,dy),(0,0));seen.add(name)
        self.assertIn('sleep_stir',seen)
    def test_study_and_quiet_are_subdued(self):
        m=Motion(0,random.Random(3));d=dict(DEFAULT,quiet=True)
        m.request('sit',0)
        for i in range(550):
            a,name,dx,dy=self.tick(m,d,i/20,True,True)
            self.assertNotIn(name.rsplit('_',1)[-1],('groom','wash','yawn'))
            self.assertEqual((dx,dy),(0,0))
    def test_gaze_exists_only_for_attentive_actions(self):
        for view in ('front','three','side'):
            for action in ('look','breathe'):
                k='seat_'+view+'_'+action
                self.assertIn(k,PATCHES)
                self.assertTrue(len(PATCHES[k])>35)
            for action in ('groom','wash','yawn'):
                self.assertNotIn('seat_'+view+'_'+action,PATCHES)
    def test_autonomous_nested_variety(self):
        counts=Counter()
        for seed in range(3):
            m=Motion(0,random.Random(seed));d=dict(DEFAULT)
            for i in range(7200):
                _,name,_,_=self.tick(m,d,i)
                if name.startswith('seat_'):counts[name.rsplit('_',1)[-1]]+=1
        for act in ('look','breathe','groom','wash','yawn'):
            self.assertGreater(counts[act],100)
        print('Nested action seconds across three 2-hour simulations:',dict(counts))
if __name__=='__main__':unittest.main()
