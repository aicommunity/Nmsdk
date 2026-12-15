import unittest

from ..axone_terminal_prefix import Prefix, initial_alignment, observe


def stream(paths, stop):
    for k in range(stop + 1):
        yield k, tuple(int(k in times) for times in paths)


class TerminalPrefixTest(unittest.TestCase):
    paths = ((3, 10, 29, 34),) * 4

    def test_only_causal_samples_consumed(self):
        def samples():
            yield from stream(self.paths, 34)
            self.fail("read beyond fourth onset")
        x = observe(samples())
        self.assertEqual(x, Prefix(34, self.paths))
        self.assertEqual(x.correction(), (31, 24, 5, 0))
        candidate, shifted = initial_alignment(x, (5,)*4, 36)
        self.assertEqual(candidate, (36, 29, 10, 5))
        self.assertEqual(shifted[0], (34, 41, 60, 65))
        self.assertEqual(shifted[3], self.paths[3])
        self.assertEqual([len(s) for s in shifted], [4]*4)
        aligned = observe(stream(shifted, 34))
        self.assertEqual(aligned.correction(), (0,)*4)
        self.assertEqual(tuple(map(len, aligned.onsets)), (1, 2, 3, 4))

    def test_high_plateau_is_a_single_event(self):
        data = [(i, (int(i in {3, 4, 5, 10, 11, 29, 34}),)*4) for i in range(35)]
        self.assertEqual(observe(data).onsets, self.paths)

    def test_missing_last_or_selected_event(self):
        with self.assertRaisesRegex(ValueError, 'no fourth'):
            observe(stream(self.paths, 33))
        with self.assertRaisesRegex(ValueError, 'missing'):
            observe(stream((self.paths[0], (3,), *self.paths[2:]), 34))
        with self.assertRaisesRegex(ValueError, 'extra'):
            observe(stream(((2, 4, 6, 8, 10), *self.paths[1:]), 34))

    def test_one_missing_onset_on_initially_equal_path_is_not_accepted(self):
        x = observe(stream(((3, 29, 34), *self.paths[1:]), 34))
        with self.assertRaises(ValueError):
            initial_alignment(x, (5,)*4, 100)

    def test_unequal_delays_and_clipping_are_not_allowed(self):
        x = Prefix(34, self.paths)
        for delays, bound in (((5,)*4, 35), ((5, 5, 5, 6), 36), ((5,)*3, 36),
                              ((True,)*4, 36), ((0,)*4, 36), ((5,)*4, 36.0)):
            with self.assertRaises(ValueError):
                initial_alignment(x, delays, bound)

    def test_reject_censored_nonbinary_or_irregular_samples(self):
        for row in ((0, (1,)*4), (0, (0,)*3), (0, (False,)*4), (0, (2,)*4),
                    (1, (0,)*4), (False, (0,)*4)):
            with self.assertRaises(ValueError):
                observe([row])

    def test_manual_prefix_cannot_contain_future_or_ambiguous_events(self):
        for x in (Prefix(33, self.paths), Prefix(35, self.paths),
                  Prefix(34, ((3, 3), *self.paths[1:])), Prefix(34, self.paths[:3]),
                  Prefix(34, ((0,), *self.paths[1:])), Prefix(34, ((True,), *self.paths[1:]))):
            with self.assertRaises(ValueError):
                x.correction()
