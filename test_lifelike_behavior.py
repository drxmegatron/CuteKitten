import random
import unittest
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

if __name__ == '__main__':
    unittest.main()
