import importlib.util
import os
from pathlib import Path
import unittest

if os.environ.get('TIMELEARNER_MATRIX_RESULTS_MODULE'):
    spec = importlib.util.spec_from_file_location('frozen_matrix_results', os.environ['TIMELEARNER_MATRIX_RESULTS_MODULE'])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    summarize = module.summarize
else:
    from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize


def result(phase, fp=0, tp=1):
    return dict(phase=phase, execution='completed', validity='valid',
                counts=dict(TP=tp, FP=fp, FN=1-tp, TN=7-fp))


class FrozenMatrixResultsTest(unittest.TestCase):
    def test_later_false_positive_is_retained_in_either_row_order(self):
        rows=[('long-r0-reset',result('long-r0-reset')),('short-r0-preserve',result('short-r0-preserve',fp=1))]
        a=summarize(rows,['long-r0-reset','short-r0-preserve'])
        b=summarize(reversed(rows),['long-r0-reset','short-r0-preserve'])
        self.assertEqual(a,b)
        self.assertTrue(a['all_declared_conditions_valid'])
        self.assertFalse(a['all_accepted_conditions_perfect'])
        self.assertEqual(a['perfect_conditions'],1)
        self.assertEqual(a['imperfect_conditions']['short-r0-preserve'],dict(TP=1,FP=1,FN=0,TN=6))

    def test_silent_model_is_a_valid_negative_result(self):
        r=summarize([('a',result('a',tp=0))],['a'])
        self.assertTrue(r['all_declared_conditions_valid'])
        self.assertFalse(r['all_accepted_conditions_perfect'])

    def test_explicit_baseline_does_not_increment_scientific_conditions(self):
        r=summarize([('baseline',result('baseline')),('a',result('a'))],['a'],extra_phases=['baseline'])
        self.assertEqual(r['accepted_conditions'],1)
        self.assertEqual(r['extra_control_count'],1)
        with self.assertRaisesRegex(ValueError,'unexpected_phase'):
            summarize([('baseline',result('baseline'))],['a'])

    def test_missing_or_failed_condition_cannot_close_matrix(self):
        self.assertFalse(summarize([('a',result('a'))],['a','b'])['all_declared_conditions_valid'])
        r=summarize([('a',dict(phase='a',execution='failed',validity='unaccepted'))],['a'])
        self.assertFalse(r['all_declared_conditions_valid'])
        self.assertFalse(r['all_accepted_conditions_perfect'])

    def test_duplicate_phase_and_incomplete_or_nonfinite_counts_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate_phase'):
            summarize([('a',result('a')),('a',result('a'))],['a'])
        r=result('a');r['counts']['TN']=6
        with self.assertRaisesRegex(ValueError,'incomplete_counts'):
            summarize([('a',r)],['a'])
        r=result('a');r['counts']['accuracy']=float('nan')
        with self.assertRaisesRegex(ValueError,'inconsistent_ratio'):
            summarize([('a',r)],['a'])


if __name__=='__main__':
    unittest.main()
