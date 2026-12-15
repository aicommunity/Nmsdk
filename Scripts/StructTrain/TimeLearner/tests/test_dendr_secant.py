import unittest

from ..dendr_secant import propose


def panel(*foils):
    return dict(goal=[0., 1., 0.], **{str(i): [0., y, 0.] for i, y in enumerate(foils)})


class SecantTest(unittest.TestCase):
    def test_internal_intersection(self):
        s = propose(panel(.9, .4), panel(.3, .8), 'goal', 1)
        self.assertAlmostEqual(s.fraction, .5)
        self.assertAlmostEqual(s.margin, .4)
        self.assertEqual(s.binding, (('0', 1), ('1', 1)))
        self.assertTrue(s.resolved)
        self.assertEqual(s.constraints, 8)

    def test_competing_target_samples_and_unresolved_tie(self):
        a = panel(.5)
        a['goal'][0] = 1.
        b = panel(.5)
        b['goal'][2] = 1.
        s = propose(a, b, 'goal', 1)
        self.assertEqual(s.fraction, .5)
        self.assertEqual(s.binding, (('0', 1), ('goal', 0), ('goal', 2)))
        self.assertFalse(propose(a, a, 'goal', 1).resolved)

    def test_parallel_redundant_and_coincident(self):
        a, b = panel(.75, .5, .75), panel(.5, .25, .5)
        s = propose(a, b, 'goal', 1)
        self.assertEqual(s.fraction, 1.)
        self.assertEqual(s.binding, (('0', 1), ('2', 1)))
        self.assertEqual(propose(b, a, 'goal', 1).fraction, 0.)

    def test_plateau_uses_first_fraction(self):
        a = panel(1., .75, .25)
        b = panel(0., .75, 1.)
        s = propose(a, b, 'goal', 1)
        self.assertEqual(s.fraction, .25)
        self.assertEqual(s.margin, .25)
        self.assertEqual(s, propose(dict(reversed(list(a.items()))), b, 'goal', 1))

    def test_off_grid_and_negative_optimum(self):
        s = propose(panel(2., 1.), panel(1., 3.), 'goal', 1)
        self.assertAlmostEqual(s.fraction, 1./3.)
        self.assertAlmostEqual(s.margin, -2./3.)
        self.assertFalse(s.resolved)

    def test_limit_is_strict(self):
        a = panel(.75)
        self.assertFalse(propose(a, a, 'goal', 1, tolerance=.125).resolved)
        self.assertTrue(propose(a, a, 'goal', 1, tolerance=.124).resolved)

    def test_rejects_bad_windows_or_identifiers(self):
        a = panel(.5)
        for b in (panel(), dict(a, goal=[1.]), dict(a, goal=[0., 1., 2., 3.]),
                  dict(a, other=[0., 1., 0.]), {'goal': [0., 1., 0.], 'b': [0., 1., 0.]}):
            with self.assertRaises(ValueError):
                propose(a, b, 'goal', 1)
        for b in (panel(), {'goal': [0., 1., 0.], '': [0., .5, 0.]}):
            with self.assertRaises(ValueError):
                propose(b, b, 'goal', 1)

    def test_rejects_bad_tick_tolerance_or_value(self):
        a = panel(.5)
        for tick in (True, 1., 0, 2, -1):
            with self.assertRaises(ValueError):
                propose(a, a, 'goal', tick)
        for value in (True, float('nan'), float('inf'), -float('inf'), '1'):
            with self.assertRaises(ValueError):
                propose(a, panel(value), 'goal', 1)
            with self.assertRaises(ValueError):
                propose(a, a, 'goal', 1, tolerance=value)
        with self.assertRaises(ValueError):
            propose(a, a, 'goal', 1, tolerance=-1.)
