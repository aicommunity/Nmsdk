"""Finite archive selection; valid negative outcomes must remain publishable."""
from copy import deepcopy
import unittest

from ..linux_closed_cadence_data2_archive import completed_rows


class CompletedOrderSourceTest(unittest.TestCase):
    def fixture(self):
        ids=[policy+'-'+str(i)for policy in ('reset','preserve')for i in range(8)]
        q=dict(schema_version=2,source_protocol='balanced_orders',expected_case_ids=ids,
            model_revision='a'*64,threshold=.07)
        rows=[dict(case_id=case_id,execution='completed',validity='valid',
            timing=dict(trials=[{}for _ in range(8)]),
            design=dict(protocol_id='frozen_eight_pattern_predecessor_balanced_order_and_reset_v1'),
            model_revision=q['model_revision'],threshold=q['threshold'],
            source_training_outcome='budget_exhausted',counts=dict(TP=1,FP=2,FN=0,TN=5))for case_id in ids]
        t=dict(execution='completed',validity='valid',completed_cases=16,observations=128,
            original_training_outcome='budget_exhausted',cases=rows)
        return q,t

    def test_complete_reordered_negative_results_are_retained_without_mutation(self):
        q,t=self.fixture();t['cases'].reverse();before=deepcopy(t)
        self.assertIs(completed_rows(q,t),t['cases'])
        self.assertEqual(t,before)
        self.assertTrue(all(r['counts']['FP']==2 for r in t['cases']))

    def test_split_output_version_keeps_the_same_complete_negative_observations(self):
        q,t=self.fixture();q['schema_version']=3;before=deepcopy(t)
        self.assertIs(completed_rows(q,t),t['cases'])
        self.assertEqual(t,before)

    def test_legacy32_selection_remains_separate_from_balanced16(self):
        rows=[{}for _ in range(32)]
        self.assertIs(completed_rows(dict(schema_version=1),dict(execution='completed',validity='valid',
            completed_cases=32,rows=rows)),rows)
        with self.assertRaises(ValueError):
            completed_rows(dict(schema_version=1),dict(execution='completed',validity='valid',completed_cases=16,rows=rows[:16]))

    def test_missing_duplicate_unexpected_and_incomplete_cases_are_rejected(self):
        for mutation in ('missing','duplicate','unexpected','incomplete'):
            q,t=self.fixture()
            if mutation=='missing':t['cases'].pop()
            if mutation=='duplicate':t['cases'][1]=deepcopy(t['cases'][0])
            if mutation=='unexpected':t['cases'][0]['case_id']='not-declared'
            if mutation=='incomplete':t['cases'][0]['timing']['trials'].pop()
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):completed_rows(q,t)

    def test_invalid_execution_changed_model_threshold_and_protocol_are_rejected(self):
        for field,value in [('execution','timeout'),('validity','invalid'),('model_revision','b'*64),
                            ('threshold',.08),('source_training_outcome','exact'),
                            ('design',dict(protocol_id='different'))]:
            q,t=self.fixture();t['cases'][3][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):completed_rows(q,t)

    def test_unclosed_or_invalid_source_and_false_total_are_rejected(self):
        for field,value in [('execution','interrupted'),('validity','invalid'),('observations',127),('completed_cases',15)]:
            q,t=self.fixture();t[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):completed_rows(q,t)


if __name__=='__main__':
    unittest.main()
