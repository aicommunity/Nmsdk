import unittest
from dataclasses import replace

from ..axone_somatic_prefix import Proposal, Sample, observe


def stream():
    for tick in range(24):
        position = tick % 6
        levels = (int(position == 1),) * 4
        # The fourth path has a shorter lag. The first three have equal lags.
        long = (0., .1, .2, .5, .2, .1)[position]
        short = (0., .1, .5, .3, .2, .1)[position]
        yield Sample(tick, levels, (long, long, long, short), 0)


def proposal(rows, delays=(2,) * 4, limit=19, threshold=1.):
    return observe(rows, delays, limit, threshold)


class SomaticPrefixTest(unittest.TestCase):
    def test_selected_peaks_and_causal_cutoff(self):
        def samples():
            for row in stream():
                if row.tick > 21:
                    self.fail('read beyond fourth confirmed peak')
                yield row
        self.assertEqual(proposal(samples()), Proposal(21, (1, 7, 13, 19),
                                                        (3, 9, 15, 20), (19, 13, 7, 2)))

    def test_nonselected_somatic_values_cannot_set_peak_times(self):
        def isolate(row):
            u = tuple(x if i == row.tick // 6 else .7 for i, x in enumerate(row.potentials))
            return replace(row, potentials=u)
        self.assertEqual(proposal(map(isolate, stream())), proposal(stream()))

    def test_incomplete_or_ambiguous_peak(self):
        rows = list(stream())
        for stop in (0, 4, 20, 21):
            with self.assertRaises(ValueError):
                proposal(rows[:stop])
        for alteration in (dict(potentials=(.5,)*4), dict(terminals=(1,)*4)):
            with self.assertRaises(ValueError):
                proposal(rows[:4] + [replace(rows[4], **alteration)] + rows[5:])

    def test_initial_fall_is_not_a_peak(self):
        rows = list(stream())
        rows[1] = replace(rows[1], potentials=(.4,)*4)
        self.assertEqual(proposal(rows).peaks[0], 3)

    def test_rejects_spike_or_crossing(self):
        rows = list(stream())
        with self.assertRaises(ValueError):
            proposal(rows, threshold=sum(rows[3].potentials) * .25)
        with self.assertRaises(ValueError):
            proposal(rows[:21] + [replace(rows[21], output=1)])

    def test_signal_shape_and_grid(self):
        rows = list(stream())
        for kw in (dict(terminals=(1,)*4), dict(terminals=(0,)*3), dict(tick=False),
                   dict(terminals=(False,)*4), dict(terminals=(0, 0, 1, 0)),
                   dict(potentials=(0.,)*3), dict(potentials=(float('nan'),)*4),
                   dict(output=False), dict(tick=1)):
            with self.assertRaises(ValueError):
                proposal([replace(rows[0], **kw)] + rows[1:])

    def test_no_clipping_or_invalid_parameters(self):
        for kw in (dict(delays=(1, 2, 2, 2)), dict(limit=18), dict(limit=19.),
                   dict(delays=(0,)*4), dict(delays=(2,)*3), dict(delays=(True,)*4),
                   dict(threshold=float('inf')), dict(threshold=0)):
            with self.assertRaises(ValueError):
                proposal(stream(), **kw)
