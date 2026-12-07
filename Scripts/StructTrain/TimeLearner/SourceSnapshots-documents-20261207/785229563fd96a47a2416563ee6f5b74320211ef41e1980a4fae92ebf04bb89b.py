"""Finite archive selection; valid negative outcomes must remain publishable."""
from copy import deepcopy
import unittest

from ..linux_closed_cadence_data2_archive import completed_rows, verify_cadence32_declaration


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


class CompletedCyclic32SourceTest(unittest.TestCase):
    def fixture(self):
        from ..linux_frozen_physical_followups import CADENCE_PHASES
        q=dict(schema_version=4,source_protocol='cyclic_cadence_32',expected_case_ids=list(CADENCE_PHASES),
            model_revision='a'*64,threshold=.07,source_declared_conditions=dict(path='/owned/declared-conditions.json',
                size=1000,sha256='b'*64))
        rows=[dict(phase=phase,execution='completed',validity='valid',model_revision=q['model_revision'],threshold=q['threshold'],
            original_training_outcome='budget_exhausted',new_Train=False,new_threshold_selection=False,
            condition_fingerprint=format(i,'064x'),counts=dict(TP=1,FP=i%5,FN=0,TN=7-i%5))
            for i,phase in enumerate(CADENCE_PHASES)]
        t=dict(execution='completed',validity='valid',completed_cases=32,declared_conditions=32,rows=rows,
            unexecuted_phases=[],new_Train=False,new_threshold_selection=False,model_revision=q['model_revision'],
            threshold=q['threshold'],original_training_outcome='budget_exhausted',
            control_git=dict(declared_conditions=q['source_declared_conditions'],before_first_native_call=True))
        d=dict(declared_conditions=32,execution_phases=q['expected_case_ids'],not_selected_phases=[],new_Train=False,
            new_threshold_selection=False,original_training_outcome='budget_exhausted',
            all_conditions={r['phase']:dict(binding=dict(condition_fingerprint=r['condition_fingerprint']))for r in rows})
        return q,t,d

    def test_complete_reordered_negative_cases_keep_original_counts(self):
        q,t,d=self.fixture();t['rows'].reverse();before=deepcopy(t)
        self.assertIs(completed_rows(q,t),t['rows']);verify_cadence32_declaration(q,t,d)
        self.assertEqual(t,before);self.assertTrue(any(r['counts']['FP']==4 for r in t['rows']))

    def test_partial_duplicate_unexpected_and_wrong_protocol_cannot_archive_as32(self):
        for mutation in ('partial','duplicate','unexpected','protocol','unexecuted'):
            q,t,d=self.fixture()
            if mutation=='partial':t['rows'].pop()
            if mutation=='duplicate':t['rows'][1]=deepcopy(t['rows'][0])
            if mutation=='unexpected':t['rows'][0]['phase']='undeclared-phase'
            if mutation=='protocol':q['source_protocol']='balanced_orders'
            if mutation=='unexecuted':t['unexecuted_phases']=['short-r7-preserve']
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):completed_rows(q,t)

    def test_changed_model_threshold_source_outcome_or_new_training_is_rejected(self):
        for field,value in [('model_revision','c'*64),('threshold',.08),('execution','timeout'),
            ('validity','invalid'),('original_training_outcome','exact'),('new_Train',True),('new_threshold_selection',True)]:
            q,t,d=self.fixture();t['rows'][2][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):completed_rows(q,t)

    def test_original_committed_condition_fingerprints_are_mandatory(self):
        for mutation in ('fingerprint','missing','late_commit','file_binding','partial_selection'):
            q,t,d=self.fixture()
            if mutation=='fingerprint':d['all_conditions'][q['expected_case_ids'][3]]['binding']['condition_fingerprint']='c'*64
            if mutation=='missing':d['all_conditions'].pop(q['expected_case_ids'][3])
            if mutation=='late_commit':t['control_git']['before_first_native_call']=False
            if mutation=='file_binding':t['control_git']['declared_conditions']=dict(path='other',size=1000,sha256='d'*64)
            if mutation=='partial_selection':d['execution_phases']=d['execution_phases'][:-1]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):verify_cadence32_declaration(q,t,d)


if __name__=='__main__':
    unittest.main()
