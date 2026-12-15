import unittest

from ..dendr_position_projection import project


class PositionProjectionTest(unittest.TestCase):
    def test_select_longer_required_displacement_and_recheck_all(self):
        calls = []

        def measure(length, ids):
            calls.append((length, ids))
            if length == 114:
                return (-7.68332713e-5, 2.3007858e-5)
            return (2.67134573e-5, 2.16128355e-5, -2.23337e-5, 2.72152962e-5)

        fit = project(115, 71, (-9.36309013e-5, -8.4415906e-7, 9.64718e-5, 2.95324e-6), measure)
        self.assertEqual(fit.length, 109)
        self.assertEqual(fit.steps, (6, 1))
        self.assertEqual(calls, [(114, (0, 1)), (109, (0, 1, 2, 3))])
        self.assertLess(fit.gaps[2], 0.)  # Another foil is now limiting.

    def test_single_step_reuses_requested_gaps(self):
        calls = []

        def measure(length, ids):
            calls.append((length, ids))
            return tuple(.02 * (i + 1) for i in ids)

        fit = project(7, 3, (0., .1, -.02, .1), measure)
        self.assertEqual(fit.gaps, (.02, .04, .06, .08))
        self.assertEqual(calls, [(6, (0, 2)), (6, (1, 3))])
        calls.clear()
        self.assertEqual(project(7, 3, (0.,) * 4, measure).length, 6)
        self.assertEqual(calls, [(6, (0, 1, 2, 3))])

    def test_equal_to_margin_does_not_pass(self):
        def measure(length, ids):
            return ((.125,) if length == 10 else (.25,) * 4)

        result = project(11, 5, (0., .25, .25, .25), measure, tolerance=.0625)
        self.assertEqual(result.length, 9)

    def test_no_proposal_for_invalid_or_resolved_case(self):
        for length, middle, values in ((4, 3, (0.,) * 4), (7, True, (0.,) * 4),
                                       (7, 3, (0.,) * 3), (7, 3, (.1,) * 4),
                                       (7, 3, (float("nan"),) * 4), (7, 3, (True,) * 4)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                project(length, middle, values, self.fail)

    def test_invalid_nonimproving_or_unreachable_step(self):
        for first in ((), (-.5,), (-.6,), (-.44,), (-.33,), (float("inf"),)):
            with self.subTest(first=first), self.assertRaises(ValueError):
                project(7, 4, (-.5, .2, .2, .2), lambda length, ids: first)

    def test_failed_direct_check_stops(self):
        calls = []

        def measure(length, ids):
            calls.append(length)
            return (-.025,) if length == 9 else (0., .1, .1, .1)

        with self.assertRaisesRegex(ValueError, "direct check"):
            project(10, 4, (-.1, .1, .1, .1), measure)
        self.assertEqual(calls, [9, 8])
