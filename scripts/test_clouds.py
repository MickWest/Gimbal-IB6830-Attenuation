"""Fast tests of the overlap assumptions. Run with python3 -I scripts/test_clouds.py."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clouds_contrails import clear_probabilities


class OverlapTests(unittest.TestCase):
    def test_one_segment(self):
        # Even an isolated peak constrains the whole sightline.
        p = clear_probabilities(np.array([0, 5000, 11112]), np.array([0.55, 0.90, 0.80]))
        self.assertAlmostEqual(p["p_clear_random_30km"], 0.10)
        self.assertEqual(p["p_clear_random_30km"], p["p_clear_max_overlap"])

    def test_two_segments(self):
        # A global cap on a product of segment means would miss this case.
        p = clear_probabilities(np.array([0, 500, 1000, 1500]), np.array([0.2, 0.6, 0.5, 0.1]))
        self.assertAlmostEqual(p["p_clear_random_1km"], 0.4 * 0.5)
        self.assertAlmostEqual(p["p_clear_random_3km"], 0.4)

    def test_exact_endpoint(self):
        p = clear_probabilities(np.arange(0, 3001, 500), np.full(7, 0.5))
        self.assertEqual(p["p_clear_random_1km"], 0.5 ** 3)
        self.assertEqual(p["p_clear_random_3km"], 0.5)

    def test_limits(self):
        s = np.linspace(0, 61000, 601)
        for peak in (0.0, 0.37, 1.0):
            cc = np.zeros_like(s)
            cc[179] = peak
            for value in clear_probabilities(s, cc).values():
                self.assertEqual(value, 1 - peak)


if __name__ == "__main__":
    unittest.main()
