"""Regression checks using the compact archived Classic/F certificate only."""
import copy
from pathlib import Path
import unittest

from compare_trajectories import build, compare

DOCS = Path(__file__).resolve().parents[4]/'Docs/StructTrain/DendrTimeLearner2'


class Comparison(unittest.TestCase):
    def setUp(self):
        report = build(DOCS, 'classic', ['F'])
        self.assertEqual(report['missing'], ['F1', 'F5'])
        self.a = report['variants']['F']
        self.b = copy.deepcopy(self.a)

    def test_closed_record(self):
        self.assertEqual(self.a['selected_ordinal'], 1)
        self.assertEqual(self.a['train_windows'], 82)
        self.assertEqual(self.a['fresh_windows'], 60)
        self.assertEqual([x['amplitude_pass']['F5'] for x in self.a['measured']],
                         [True, False, False, False])
        self.assertFalse(any(x['timing_pass'] for x in self.a['measured']))
        self.assertTrue(compare(self.a, self.b)['both_fresh_passes_equal'])

    def test_shorter_is_censored(self):
        self.b['measured'].pop()
        self.assertEqual(compare(self.a, self.b)['candidate_action_prefix'],
                         dict(equal_count=3, first_difference=None, shorter_exhausted=True))

    def test_distinguish_actions_and_measurements(self):
        self.b['measured'][1]['measurement']['low'] -= .01
        result = compare(self.a, self.b)
        self.assertEqual(result['candidate_action_prefix']['equal_count'], 4)
        self.assertEqual(result['candidate_and_residual_prefix']['first_difference'], 2)

    def test_invalid_fresh_is_not_equality(self):
        self.b['scores']['passes'][1]['paths'] = None
        self.assertIsNone(compare(self.a, self.b)['both_fresh_passes_equal'])

    def test_unmatched_start(self):
        self.b['initial'] = 'another graph'
        with self.assertRaises(ValueError):
            compare(self.a, self.b)


if __name__ == '__main__':
    unittest.main()
