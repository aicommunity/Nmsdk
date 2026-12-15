import unittest

from ..dendr_distal_balance import Response, balance


def response(peak, slope=0., shoulder=.2):
    return Response((0., peak, shoulder), (0., slope, 0.))


def example(**changes):
    args = dict(target=response(.5), early=response(.46, 1.),
                late=response(.50, -1.), others=(response(.47),),
                isolated=response(.3), tick=1)
    return balance(**dict(args, **changes))


class DistalBalanceTest(unittest.TestCase):
    def test_intersection_and_orientation(self):
        fit = example()
        self.assertAlmostEqual(fit.relative_change, .02)
        self.assertAlmostEqual(fit.predicted_gap, .02)
        self.assertEqual(fit.active_tick, 1)
        swapped = example(early=response(.50, -1.), late=response(.46, 1.))
        self.assertAlmostEqual(swapped.relative_change, fit.relative_change)

    def test_other_time_or_packet_can_veto(self):
        for other in (response(.49), response(.3, shoulder=.49)):
            with self.assertRaisesRegex(ValueError, "another sample"):
                example(others=(other,))
        with self.assertRaisesRegex(ValueError, "coincide"):
            example(early=response(.46, 1., .48))

    def test_infeasible_or_outside_trust_region(self):
        for args in (dict(early=response(.46, -2.)), dict(maximum=.01),
                     dict(early=response(.51, 1.)), dict(maximum=.05),
                     dict(tolerance=0.), dict(tick=True), dict(tick=0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                example(**args)

    def test_malformed_trace_or_affected_isolated_path(self):
        for bad in (response(.3, 1.e-15), response(.3, float("nan")),
                    response(float("inf")), response(.2), response(1.),
                    Response((0., .3), (0., 0.)), Response((0., .3, .2), ())):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                example(isolated=bad)
