import unittest

from Scripts.StructTrain.TimeLearner.common_affine_region import Region
from Scripts.StructTrain.TimeLearner.common_contrast_training import (
    aligned_delays, calibrated_level, correct_tip, onset_regions, train_axonal, fit_stem, stem_cover,
)


class ContrastTrainingTests(unittest.TestCase):
    def test_slope_units(self):
        self.assertEqual(correct_tip(100, -1, 4, 6, 1), 50)
        self.assertEqual(correct_tip(100, -1, 4, 4, 1), 66)

    def test_stop(self):
        for slope in (0, 1, float("nan")):
            with self.assertRaises(ValueError):
                correct_tip(100, -1, slope, 2, 1)

    def test_equalized(self):
        self.assertEqual(aligned_delays([27, 194, 360, 527], 40), [540, 373, 207, 40])
        with self.assertRaises(ValueError):
            aligned_delays([1, 2, 2, 4], 40)

    def test_timing(self):
        self.assertEqual(calibrated_level([3, 1, 7], [[0, 1, 2]], 2, .01), 5)
        for controls in ([], [[0, 1, 7]], [[0, 1]], [[0, float("nan"), 1]]):
            with self.assertRaises(ValueError):
                calibrated_level([0, 1, 7], controls, 2, .01)

    def test_fit(self):
        edges = list(range(8))
        def signal(seq, delays):
            return [0, 2, 5] if seq == edges else [1, 3, 2]
        self.assertEqual(train_axonal(edges, [list(range(1, 9))], signal, 2, .01, 1),
                         ([7, 5, 3, 1], 4))

    def test_affine_branches(self):
        box = Region.box(-1, 1, 0, 1)
        def events(history):
            yield 0, 1, 0, 0
            for k in range(1, 8):
                yield -1, 0, 0, k
        paths = onset_regions(box, events, 0, through=7)
        self.assertEqual([p[0] for p in paths], [tuple(range(7)), tuple(range(1, 8))])
        for options in (dict(through=6), dict(through=7, max_paths=1)):
            with self.assertRaises(ValueError):
                onset_regions(box, events, 0, **options)

    def test_direct_stem(self):
        target = (20, 187, 353, 520)
        controls = [(20, 188, 353, 520), (20, 186, 352, 520)]
        delays, level = fit_stem(target, controls, 2.1598832842500046, .019279869369902336)
        self.assertEqual(delays, [540, 373, 207, 40])
        self.assertAlmostEqual(level, .05767058851123774, places=14)

    def test_same_prefix(self):
        target = (20, 187, 353, 520)
        history = (27, 51, 194, 215, 360, 382, 527, 548)
        paths = stem_cover(target, history, (20, 188, 353, 520))
        self.assertEqual({seq[::2] for seq, _ in paths}, {(27, 195, 360, 527)})
        self.assertTrue(all(seq[:2] == history[:2] for seq, _ in paths))
