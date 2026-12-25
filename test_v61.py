"""Behaviour simulation at one-second resolution; no Tk/window needed."""
import unittest, random, collections
from motion import Motion, CLIPS, TRAVEL, NEW_ACTIONS
from brain import DEFAULT

def simulate(seed,seconds=14400,study=False,roam=True,hour=12):
    m=Motion(0,random.Random(seed)); d=dict(DEFAULT,roam=roam)
    counts=collections.Counter(); starts=collections.defaultdict(list)
    previous=None; x=800.
    for t in range(seconds):
        if t%60==0: d['fullness']=max(0,d['fullness']-1)
        key,f,dx,dy,delay=m.advance(t,d,hour,(x,1600-x),study,study=study)
        assert 0<=f<CLIPS[key]['n'] and delay>0 and 0<=d['energy']<=100
        x=max(0,min(1600,x+dx))
        if study: assert dx==dy==0
        counts[key]+=1
        if key!=previous:
            starts[key].append(t); previous=key
    return counts,starts

class BehaviourTests(unittest.TestCase):
    def test_five_four_hour_sessions(self):
        for seed in range(5):
            c,s=simulate(seed)
            for a in (*NEW_ACTIONS,'sleep','walk','play','stretch'):
                self.assertGreaterEqual(len(s[a]),10,(seed,a))
                self.assertLess(max(b-a for a,b in zip(s[a],s[a][1:])),900,(seed,a))
            self.assertTrue(.20<c['sleep']/14400<.45)
            self.assertTrue(.15<c['sit']/14400<.40)
            self.assertLess(c['walk']/14400,.12)
            self.assertGreater(c['groom'],c['walk']/2)

    def test_study(self):
        c,s=simulate(17,1500,study=True)
        self.assertFalse(set(TRAVEL)&set(c))
        self.assertNotIn('play',c)
        self.assertGreater(c['sit']+c['sleep'],1200)

    def test_quiet_preserves_manual(self):
        d=dict(DEFAULT,quiet=True)
        m=Motion(0,random.Random(2))
        for t in range(10):
            self.assertEqual(m.advance(t,d,12,(700,700),True)[0],'idle')
        m.request('walk',10)
        self.assertEqual(m.advance(10.1,d,12,(700,700))[0],'walk')

    def test_sitting_interrupt(self):
        m=Motion(0,random.Random(7));d=dict(DEFAULT)
        m.request('sit',0,auto=True)
        for t in range(9): m.advance(t,d,12,(700,700))
        m.request('pet',9)
        self.assertEqual(m.queued,'pet')
        self.assertIsNotNone(m.reverse_from)
        self.assertEqual(m.advance(10.5,d,12,(700,700))[0],'pet')

    def test_wake_sequence(self):
        m=Motion(0,random.Random(5));d=dict(DEFAULT)
        m.request('sleep',0,auto=True)
        seen=[]
        for t in range(220):
            a=m.advance(t,d,12,(700,700))[0]
            if not seen or a!=seen[-1]:seen.append(a)
        wake=seen.index('wake')
        actions=[x for x in seen[wake+1:] if x!='idle']
        self.assertEqual(actions[:3],['yawn','stretch','groom'])
        m.request('pet',220)
        self.assertEqual(m.sequence,[])

    def test_energy_by_activity(self):
        d=dict(DEFAULT,energy=50)
        m=Motion(0,random.Random(2))
        m.request('run',0)
        for t in range(1,4): m.advance(t,d,12,(700,700))
        self.assertLess(d['energy'],50)
        m.enter('sleep',4)
        for t in range(4,65): m.advance(t,d,12,(700,700))
        self.assertGreater(d['energy'],50)

    def test_cooldowns(self):
        _,starts=simulate(3)
        for name in ('run','jump','walk','play','sit'):
            self.assertGreaterEqual(min(b-a for a,b in zip(starts[name],starts[name][1:])),25)

if __name__=='__main__':
    unittest.main()
