import random
import unittest
import tempfile
from pathlib import Path
from brain import PetState
from motion import Motion

class LifelikeBehaviorTests(unittest.TestCase):
    def test_curiosity_increases_then_fades(self):
        m = Motion(0, random.Random(1))
        m.observe(1, (100, 0))
        m.observe(2, (140, 0))
        peak = m.curiosity
        self.assertGreater(peak, .5)
        for t in range(3, 25):
            m.observe(t, (140, 0))
        self.assertLess(m.curiosity, peak)

    def test_tired_kitten_avoids_strenuous_activity(self):
        m = Motion(0, random.Random(1))
        m.not_before = 1000
        d = dict(energy=20, fullness=80, affection=40, roam=True)
        for t in range(1, 20):
            self.assertIn(m.choice(t, d, 12), ('sit', 'groom', 'yawn', 'idle'))

    def test_temperament_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'memory.json'
            state = PetState(path)
            self.assertTrue(80 <= state.data['temperament'] <= 120)
            state.save()
            self.assertEqual(PetState(path).data['temperament'], state.data['temperament'])

    def test_investigation_gates(self):
        m = Motion(0, random.Random(1))
        m.curiosity = .9
        m.cursor_interest_at = 100
        d = dict(roam=True, tracking=True, energy=80, fullness=80)
        self.assertTrue(m.wants_investigation(100, d, (120, 0)))
        for key, value in [('roam', False), ('tracking', False), ('energy', 40), ('fullness', 20)]:
            self.assertFalse(m.wants_investigation(100, dict(d, **{key: value}), (120, 0)))
        self.assertFalse(m.wants_investigation(104, d, (120, 0)))
        self.assertFalse(m.wants_investigation(100, d, (20, 0)))
        m.investigate_due = 200
        self.assertFalse(m.wants_investigation(100, d, (120, 0)))

    def test_rest_zone_learning_and_sampling(self):
        m = Motion(0, random.Random(1))
        d = dict(rest_zones=[0,0,0], active_hours=[0]*24)
        m.clip = 'sit'
        m.learn_habits(30,d,12,(900,100))
        m.learn_habits(31,d,12,(900,100))
        self.assertEqual(d['rest_zones'], [0,0,1])
        m.clip = 'walk'
        m.learn_habits(60,d,12,(900,100))
        self.assertEqual(d['active_hours'][12],1)

    def test_familiar_direction_bias(self):
        m = Motion(0, random.Random(1))
        d = dict(rest_zones=[0,0,10])
        self.assertGreater(sum(m.preferred_direction(d,(100,900))==1 for _ in range(200)),130)

    def test_habits_survive_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'memory.json'
            state = PetState(path)
            state.data['rest_zones'][2]=8
            state.data['active_hours'][12]=4
            state.save()
            loaded=PetState(path)
            self.assertEqual(loaded.data['rest_zones'],[0,0,8])
            self.assertEqual(loaded.data['active_hours'][12],4)

    def test_emotional_fatigue_and_recovery(self):
        m=Motion(0,random.Random(1))
        d=dict(energy=25,affection=70)
        m.update_emotion(0,d)
        self.assertEqual(m.emotion,'sleepy')
        self.assertLess(m.emotional_weight('run'),1)
        d['energy']=80
        m.update_emotion(9,d)
        self.assertEqual(m.emotion,'affectionate')

    def test_startle_is_temporary(self):
        m=Motion(0,random.Random(1))
        d=dict(energy=80,affection=50)
        m.observe(1,(180,0))
        m.observe(2,(50,0))
        m.update_emotion(2,d)
        self.assertEqual(m.emotion,'startled')
        m.update_emotion(7,d)
        self.assertNotEqual(m.emotion,'startled')

    def test_boredom_and_curiosity_weights(self):
        m=Motion(0,random.Random(1))
        d=dict(energy=80,affection=50)
        m.curiosity=.2
        m.update_emotion(200,d)
        self.assertEqual(m.emotion,'bored')
        self.assertGreater(m.emotional_weight('walk'),1)
        m.curiosity=.9
        m.update_emotion(210,d)
        self.assertEqual(m.emotion,'curious')

    def test_exploration_pause_is_bounded(self):
        m=Motion(0,random.Random(1))
        self.assertTrue(m.exploration_pause(25,dict(roam=True)))
        self.assertGreaterEqual(m.decide,26.5)
        self.assertLessEqual(m.decide,28.5)
        self.assertFalse(m.exploration_pause(30,dict(roam=True)))

    def test_pause_respects_user_control(self):
        m=Motion(0,random.Random(1))
        m.user_plan=True
        self.assertFalse(m.exploration_pause(30,dict(roam=True)))
        m.user_plan=False
        self.assertFalse(m.exploration_pause(30,dict(roam=False)))

    def test_wake_sequence_matches_energy(self):
        m=Motion(0,random.Random(1))
        self.assertEqual(m.wake_sequence(dict(energy=30)),['yawn','groom'])
        self.assertEqual(m.wake_sequence(dict(energy=80)),['yawn','stretch','groom'])

if __name__ == '__main__':
    unittest.main()
