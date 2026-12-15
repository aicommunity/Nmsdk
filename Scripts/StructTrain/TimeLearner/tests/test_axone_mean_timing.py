import unittest
from dataclasses import replace

from ..axone_mean_timing import Proposal, Sample, observe


def trace():
    values = (0., .4, .1, .2, .5, .2, .3, .1, .2, .4, .2, .1, 0., 0., 0.)
    return [Sample(k, y, 0) for k, y in enumerate(values)]


def proposal(rows, delays=(2,) * 4, limit=10, threshold=1., last_tick=14):
    return observe(rows, delays, limit, threshold, last_tick=last_tick)


class MeanTimingTest(unittest.TestCase):
    def test_alignment_and_full_consumption(self):
        rows = iter(trace())
        self.assertEqual(proposal(rows), Proposal((1, 4, 6, 9), (10, 7, 5, 2), 10, 14))
        self.assertIsNone(next(rows, None))

    def test_longer_quiet_tail_changes_only_validation_tick(self):
        extended = trace() + [Sample(15, 0., 0)]
        p = proposal(trace())
        self.assertEqual(proposal(extended, last_tick=15), replace(p, checked_through=15))

    def test_late_fifth_peak_vetoes_proposal(self):
        rows = trace()
        rows[13] = replace(rows[13], potential=.1)
        with self.assertRaisesRegex(ValueError, 'extra peak'):
            proposal(rows)

    def test_incomplete_or_extra_samples(self):
        rows = trace()
        for seq in ([], rows[:11], rows[:-1], rows[:11] + rows[12:],
                    rows + [Sample(15, 0., 0)], rows + [rows[-1]]):
            with self.assertRaises(ValueError):
                proposal(seq)

    def test_incomplete_or_ambiguous_peaks(self):
        for i, value in ((6, .2), (6, .1), (10, .4), (14, .2)):
            rows = trace()
            rows[i] = replace(rows[i], potential=value)
            with self.assertRaises(ValueError):
                proposal(rows)

    def test_malformed_signal_or_discharge_after_four_peaks(self):
        for kw in (dict(tick=13.), dict(tick=False), dict(output=1), dict(output=False),
                   dict(output=float('nan')), dict(potential=True), dict(potential=-.1),
                   dict(potential=float('inf')), dict(potential=float('nan')),
                   dict(potential=1.), dict(potential=1.2)):
            rows = trace()
            rows[13] = replace(rows[13], **kw)
            with self.assertRaises(ValueError):
                proposal(rows)

    def test_rejects_nonzero_start_and_threshold_touch(self):
        rows = trace()
        with self.assertRaises(ValueError):
            proposal([Sample(0, .1, 0)] + rows[1:])
        with self.assertRaises(ValueError):
            proposal(rows, threshold=.5)

    def test_parameters_and_no_clipping(self):
        for kw in (dict(delays=(1, 2, 2, 2)), dict(delays=(1,) * 3),
                   dict(delays=(0,) * 4), dict(delays=(True,) * 4), dict(limit=9),
                   dict(limit=10.), dict(threshold=0), dict(threshold=float('inf')),
                   dict(last_tick=7), dict(last_tick=14.)):
            with self.assertRaises(ValueError):
                proposal(trace(), **kw)
