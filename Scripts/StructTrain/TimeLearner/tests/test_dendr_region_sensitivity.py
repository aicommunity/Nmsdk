import unittest

from .. import dendr_input_prediction as inp
from .. import dendr_region_sensitivity as region
from ..native_evidence import EvidenceError


class RegionTest(unittest.TestCase):
    def setUp(self):
        self.drive = [[float(i <= k < i+8)*1.e-8 for k in range(90)]
                      for i in (0, 9, 18)]

    def test_baseline_and_gradient(self):
        for length in (4, 9):
            y, dy = region.response(self.drive, length, 3)
            self.assertEqual(y, inp.whole(self.drive, length, 3))
            h = 1.e-5
            l, _ = region.response(self.drive, length, 3, 1.-h)
            r, _ = region.response(self.drive, length, 3, 1.+h)
            self.assertGreater(max(map(abs, dy)), 1.e-4)
            self.assertLess(max(abs((b-a)/(2*h)-d) for a,b,d in zip(l,r,dy)), 4.e-10)

    def test_zero_drive_on_modified_region(self):
        self.drive[0] = [0.]*90
        y, dy = region.response(self.drive, 8, 3, .98)
        self.assertEqual(y, inp.whole(self.drive, 8, 3))
        self.assertFalse(any(dy))

    def test_invalid_inputs(self):
        for args in ((8, 8, 1.), (10, 1, 1.), (8, 3, True), (8, 3, .979),
                     (8, 3, 1.021), (8, 3, float('nan'))):
            with self.assertRaises(EvidenceError):
                region.response(self.drive, *args)
        self.drive[1].pop()
        with self.assertRaises(EvidenceError):
            region.response(self.drive, 8, 3)

    def test_nonmonotone_distal(self):
        self.drive[0][1] = 2.e-7
        with self.assertRaisesRegex(EvidenceError, 'region_nonmonotone'):
            region.response(self.drive, 9, 3)


class BalanceTest(unittest.TestCase):
    def setUp(self):
        self.rows = [([.1,.2,v,.3], [0.,0.,d,0.])
                     for v,d in ((.49, .5), (.52, 0.), (.50, -.5))]

    def test_linear_intersection(self):
        a = region.balance(self.rows, 1, 2)
        self.assertAlmostEqual(a['scale'], 1.01)
        self.assertAlmostEqual(a['near_margin'], .025)
        self.assertAlmostEqual(a['early_margin'], .42)

    def test_limits_and_flat_contrast(self):
        self.rows[0][0][2] = .45
        with self.assertRaisesRegex(EvidenceError, 'step_limit'):
            region.balance(self.rows, 1, 2)
        self.rows[0][1][2] = -.5
        with self.assertRaisesRegex(EvidenceError, 'flat_contrast'):
            region.balance(self.rows, 1, 2)

    def test_wrong_peak(self):
        self.rows[1][1][1] = 40.
        with self.assertRaisesRegex(EvidenceError, 'peak_moved'):
            region.balance(self.rows, 1, 2)
        self.rows[2][0][1] = .5
        with self.assertRaisesRegex(EvidenceError, 'unresolved_peak'):
            region.balance(self.rows, 1, 2)

    def test_negative_margin(self):
        self.rows[1][0][2] = .49
        with self.assertRaisesRegex(EvidenceError, 'nonpositive_margin'):
            region.balance(self.rows, 1, 2)
