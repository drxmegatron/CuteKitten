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

if __name__ == '__main__':
    unittest.main()
