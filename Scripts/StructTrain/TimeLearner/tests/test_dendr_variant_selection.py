"""Synthetic decision faults on the real pinned 120-condition comparison.

No synthetic value in this module is a scientific observation or admission.
"""
from copy import deepcopy
import os
from pathlib import Path
import unittest

from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix
from Scripts.StructTrain.TimeLearner.dendr_variant_selection import propose, accept_after_Test
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class VariantSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = load_matrix(Path(os.environ['TIMELEARNER_DENDR2_SDK']))
        cls.conditions = [c for c in cls.matrix if c['variant'] in ('F', 'F1', 'F5')]

    def records(self):
        return [dict(condition_id=c['id'], frequency_hz=2000 if c['receiver_capacity_f'] == 1e-9 else 20000,
            training_physical_windows={'F':1000, 'F1':900, 'F5':800}[c['variant']],
            calibration_success=True, Cal_early_target_response=False, training_converged=True,
            training_result={'synthetic':c['id']+'/Train'}, Cal_result={'synthetic':c['id']+'/Cal'},
            frozen_model={'synthetic':c['id']+'/model'}, frozen_revision='a'*64, frozen_threshold=.1)
            for c in self.conditions]

    def evaluations(self, proposal):
        result = {}
        for r in proposal['records']:
            trials = [dict(sample_id='matrix_0', label='target', classification='TP', early_spikes=[])]+[
                dict(sample_id=f'test_{i:03}', label='foil', classification='TN', early_spikes=[])
                for i in range(256)]
            result[r['condition_id']] = dict(frozen_model=r['frozen_model'], result=dict(phase='Test',
                physical_windows=257, full_primary_checked=True, actual_source_intervals_checked=True,
                metrics=dict(validity='valid', trials=trials, model_revision=r['frozen_revision'],
                    effective_threshold=r['frozen_threshold'])))
        return result

    def pair(self, evaluations):
        baseline = next(k for k in evaluations if k.endswith('_f'))
        return (evaluations[baseline]['result']['metrics']['trials'],
            evaluations[baseline[:-1]+'f1']['result']['metrics']['trials'])

    def test_priority_1_percent_before_5_percent_on_all_forty_cells(self):
        result = propose(self.matrix, self.records())
        self.assertEqual(result['selected_variant'], 'F1')
        self.assertEqual(result['complete_matched_cells'], 40)
        self.assertFalse(result['Test_used'] or result['criterion_adopted'])

    def test_5_percent_is_proposed_only_if_1_percent_fails_before_Test(self):
        records = self.records()
        next(r for r in records if r['condition_id'].endswith('_f1'))['calibration_success'] = False
        self.assertEqual(propose(self.matrix, records)['selected_variant'], 'F5')

    def test_equal_Train_budget_or_new_Cal_early_response_blocks_candidate(self):
        for fault in ('same_budget', 'new_early'):
            records = self.records()
            for r in records:
                if r['condition_id'].endswith(('_f1', '_f5')):
                    if fault == 'same_budget': r['training_physical_windows'] = 1000
                    else: r['Cal_early_target_response'] = True
            self.assertIsNone(propose(self.matrix, records)['selected_variant'])

    def test_missing_duplicate_Test_field_or_control_frequency_cannot_enter_proposal(self):
        for fault in ('missing', 'duplicate', 'Test', 'frequency'):
            records = self.records()
            if fault == 'missing': records.pop()
            elif fault == 'duplicate': records[-1] = deepcopy(records[0])
            elif fault == 'Test': records[0]['Test_FP'] = 0
            else: next(r for r in records if r['frequency_hz'] == 2000)['frequency_hz'] = 20000
            with self.assertRaises(EvidenceError): propose(self.matrix, records)

    def test_paired_Test_accepts_only_the_predeclared_variant(self):
        proposal = propose(self.matrix, self.records())
        result = accept_after_Test(proposal, self.evaluations(proposal))
        self.assertEqual(result['accepted_variant'], 'F1')
        self.assertFalse(result['alternative_selected_after_Test'])

    def test_equal_FP_totals_cannot_hide_a_new_FP_on_another_pattern(self):
        proposal = propose(self.matrix, self.records()); evaluations = self.evaluations(proposal)
        baseline, candidate = self.pair(evaluations)
        baseline[1]['classification'] = 'FP'; candidate[2]['classification'] = 'FP'
        result = accept_after_Test(proposal, evaluations)
        self.assertFalse(result['criterion_adopted'])
        self.assertEqual(result['regressions'][0]['sample_id'], 'test_001')
        self.assertEqual(result['regressions'][0]['reasons'], ['new_FP'])

    def test_new_FN_and_early_target_are_reported_separately(self):
        proposal = propose(self.matrix, self.records()); evaluations = self.evaluations(proposal)
        _, candidate = self.pair(evaluations)
        candidate[0].update(classification='FN', early_spikes=[.01])
        reasons = accept_after_Test(proposal, evaluations)['regressions'][0]['reasons']
        self.assertEqual(reasons, ['new_FN', 'new_early_target_response'])

    def test_rejected_1_percent_does_not_switch_to_successful_5_percent_after_Test(self):
        proposal = propose(self.matrix, self.records()); evaluations = self.evaluations(proposal)
        self.pair(evaluations)[1][1]['classification'] = 'FP'
        result = accept_after_Test(proposal, evaluations)
        self.assertIsNone(result['accepted_variant'])
        self.assertEqual(result['selected_before_Test'], 'F1')

    def test_Test_cannot_change_model_threshold_or_leave_a_condition_unchecked(self):
        proposal = propose(self.matrix, self.records())
        for fault in ('model', 'threshold', 'missing', 'revision'):
            evaluations = self.evaluations(proposal); identity = next(iter(evaluations))
            if fault == 'model': evaluations[identity]['frozen_model'] = {'synthetic':'changed'}
            elif fault == 'threshold': evaluations[identity]['result']['metrics']['effective_threshold'] = .2
            elif fault == 'revision': evaluations[identity]['result']['metrics']['model_revision'] = 'b'*64
            else: evaluations.pop(identity)
            with self.assertRaises(EvidenceError): accept_after_Test(proposal, evaluations)

    def test_mutated_preTest_decision_is_rejected(self):
        proposal = propose(self.matrix, self.records()); evaluations = self.evaluations(proposal)
        proposal['selected_variant'] = 'F5'
        with self.assertRaisesRegex(EvidenceError, 'proposal_changed'):
            accept_after_Test(proposal, evaluations)


if __name__ == '__main__': unittest.main()
