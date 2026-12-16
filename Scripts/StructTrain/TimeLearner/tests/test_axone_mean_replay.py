"""Mean replay is restricted to the symmetric, silent development receiver."""
from unittest import TestCase

from ..axone_development_response import _soma
from ..axone_mean_replay import replay
from ..axone_mean_threshold import _response
from ..axone_mean_timing import Sample


class MeanReplayTest(TestCase):
    onsets = (107, 469, 549, 623)
    delays = (556, 195, 116, 40)
    level = .05831206629275624

    def trace(self, onsets=None):
        edges = tuple(t for a in (onsets or self.onsets) for t in (a, a + 20))
        return (Sample(k, x, 0) for k, x in enumerate(_soma(edges)))

    def predict(self, samples, **changes):
        settings = dict(initial=(40,) * 4, frequency=20000, threshold=1.,
                        delays=self.delays, level=self.level)
        settings.update(changes)
        return replay(samples, **settings)

    def test_seeded_target_prefix_ends_before_feedback(self):
        actual = self.predict(self.trace())
        expected = _response(self.onsets, self.delays)
        self.assertEqual(actual.crossing, 648)
        self.assertEqual(actual.potential, expected[:650])

    def test_nearby_silent_input_uses_its_own_waveform(self):
        starts = (107, 468, 549, 623)
        actual = self.predict(self.trace(starts))
        self.assertIsNone(actual.crossing)
        self.assertEqual(actual.potential, _response(starts, self.delays))
        self.assertEqual(len(actual.potential), 30001)

    def test_common_delay_is_a_translation_with_a_zero_prefix(self):
        raw = list(self.trace())
        out = self.predict(iter(raw), delays=(44,) * 4, level=1.)
        self.assertEqual(out.potential, (0.,) * 4 + tuple(s.potential for s in raw[:-4]))

    def test_uncertain_crossing_is_rejected(self):
        peak = max(_response(self.onsets, self.delays))
        for delta in (-2.e-10, 0., 2.e-10):
            with self.assertRaisesRegex(ValueError, "unresolved crossing"):
                self.predict(self.trace(), level=peak + delta)

    def test_invalid_settings(self):
        for changes in (dict(initial=(41,) * 4), dict(initial=(40, 41, 40, 40)),
                        dict(frequency=10000), dict(threshold=.5), dict(level=True),
                        dict(level=0.), dict(level=float('nan')), dict(level=1.1),
                        dict(delays=(40,) * 3), dict(delays=[40] * 4),
                        dict(delays=(12001, 40, 40, 40)), dict(delays=(40.,) * 4),
                        dict(delays=(39,) * 4)):
            with self.assertRaises(ValueError):
                self.predict(self.trace(), **changes)

    def test_tail_must_be_valid_even_after_predicted_onset(self):
        data = list(self.trace())
        for end in ([], [Sample(30000, 0., 1)], [Sample(30000, .1, 0)],
                    [Sample(30000, float('nan'), 0)], [Sample(29999, 0., 0)]):
            with self.assertRaises(ValueError):
                self.predict(iter(data[:-1] + end))

    def test_truncated_delayed_response(self):
        with self.assertRaisesRegex(ValueError, "truncated replay"):
            self.predict(self.trace((29100, 29400, 29600, 29900)))
