"""Real frozen DATA declarations; position/predecessor balance is not science."""
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import unittest

from ..frozen_physical_order_study import PROTOCOL, balanced_orders, condition, declare_job
from ..native_evidence import EvidenceError, load
from ..physical_model_data_evidence import audit_physical_model_data


class BalancedOrderCombinatoricsTest(unittest.TestCase):
    def test_exact_positions_and_all_directed_pairs_without_cyclic_boundary(self):
        samples = [f'sample-{i}' for i in range(8)]
        rows = balanced_orders(samples)
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(set(row) == set(samples) for row in rows))
        for i in range(8):
            self.assertEqual({row[i] for row in rows}, set(samples))
        self.assertEqual(Counter((a, b) for row in rows for a, b in zip(row, row[1:])),
                         Counter({(a, b): 1 for a in samples for b in samples if a != b}))
        self.assertEqual(samples, [f'sample-{i}' for i in range(8)])

    def test_invalid_ids_are_rejected(self):
        for ids in ([], ['a']*8, list(range(8)), ['']+[str(i) for i in range(7)]):
            with self.subTest(ids=ids), self.assertRaises(EvidenceError):
                balanced_orders(ids)


class FrozenPhysicalOrderDesignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(os.environ['TIMELEARNER_ITI_SOURCE'])
        cls.original = load(source/'job.json')
        cls.runtime = load(source/'runtime.json')
        cls.threshold = audit_physical_model_data(cls.original['source_model_data'], frozen=True)['effective_threshold']

    def job(self, index, **kwargs):
        return declare_job(self.original, kwargs.pop('run_id', 'balanced/a1'), order_index=index,
            cadence=kwargs.pop('cadence', 'short'), reset_policy=kwargs.pop('reset_policy', 'preserve_neuron_dynamics'))

    def test_all_orders_preserve_real_model_pattern_labels_and_native_tick_windows(self):
        original = deepcopy(self.original)
        positions, predecessors = set(), set()
        source_patterns = {t['sample_id']: (t['label'], t['pattern_hash'], t['pattern_isi']) for t in original['trials']}
        for index in range(8):
            job, design = self.job(index)
            positions.add(design['target_position']); predecessors.add(design['target_predecessor'])
            self.assertEqual(job['source_model_data'], original['source_model_data'])
            self.assertEqual(job['criterion'], original['criterion'])
            self.assertEqual({t['sample_id']: (t['label'], t['pattern_hash'], t['pattern_isi']) for t in job['trials']}, source_patterns)
            self.assertEqual(job['trials'][0]['reset_policy'], 'reset_per_trial')
            self.assertTrue(all(t['reset_policy'] == 'preserve_neuron_dynamics' for t in job['trials'][1:]))
            self.assertTrue(all(t['duration'] == .69 for t in job['trials'][:-1]))
            self.assertGreaterEqual(job['trials'][-1]['duration']-sum(job['trials'][-1]['pattern_isi']), 2.)
            self.assertEqual(job['maximum_model_ticks'], sum(t['maximum_samples']-1 for t in job['trials']))
            self.assertEqual(design['protocol_id'], PROTOCOL)
            self.assertNotIn('rotation', design)
            self.assertFalse(design['all_permutations_checked'])
            self.assertIsNone(design['expected_response_counts'])
        self.assertEqual(positions, set(range(8)))
        self.assertEqual(predecessors, {None} | {t['sample_id'] for t in original['trials'] if t['label'] == 'foil'})
        self.assertEqual(self.original, original)

    def test_reset_pair_changes_only_reset_policy_and_condition(self):
        for index in range(8):
            a, ad = self.job(index)
            b, bd = self.job(index, reset_policy='reset_per_trial')
            self.assertEqual(ad['sample_order'], bd['sample_order'])
            for x, y in zip(a['trials'], b['trials']):
                self.assertEqual({k:v for k,v in x.items() if k != 'reset_policy'},
                                 {k:v for k,v in y.items() if k != 'reset_policy'})
            self.assertTrue(all(t['reset_policy'] == 'reset_per_trial' for t in b['trials']))
            self.assertNotEqual(condition(a, ad, self.runtime, threshold=self.threshold)['condition_fingerprint'],
                                condition(b, bd, self.runtime, threshold=self.threshold)['condition_fingerprint'])

    def test_identity_ignores_attempt_and_binary_location_but_observes_order(self):
        a, ad = self.job(0)
        b, bd = self.job(0, run_id='balanced/another-attempt')
        runtime = deepcopy(self.runtime); runtime['executable']['path'] = 'another-place/same-executable'
        self.assertEqual(condition(a, ad, self.runtime, threshold=self.threshold)['condition_fingerprint'],
                         condition(b, bd, runtime, threshold=self.threshold)['condition_fingerprint'])
        c, cd = self.job(1)
        self.assertNotEqual(condition(a, ad, self.runtime, threshold=self.threshold)['condition_fingerprint'],
                            condition(c, cd, self.runtime, threshold=self.threshold)['condition_fingerprint'])

    def test_bad_order_index_is_rejected(self):
        for index in (-1, 8, True, 1.5):
            with self.subTest(index=index), self.assertRaises(EvidenceError):
                self.job(index)

    def test_long_step_changes_observation_schedule_without_changing_the_frozen_task(self):
        before = deepcopy(self.original)
        short, sd = self.job(3, cadence='short')
        long, ld = self.job(3, cadence='long')
        self.assertEqual(short['source_model_data'], long['source_model_data'])
        self.assertEqual(short['criterion'], long['criterion'])
        self.assertEqual(sd['sample_order'], ld['sample_order'])
        self.assertEqual(sd['target_predecessor'], ld['target_predecessor'])
        self.assertEqual(ld['duration_before_final_trial'], 2.)
        self.assertTrue(all(t['duration'] == 2. for t in long['trials'][:-1]))
        self.assertGreaterEqual(long['trials'][-1]['duration']-sum(long['trials'][-1]['pattern_isi']), 2.)
        self.assertNotEqual(condition(short, sd, self.runtime, threshold=self.threshold)['condition_fingerprint'],
                            condition(long, ld, self.runtime, threshold=self.threshold)['condition_fingerprint'])
        self.assertEqual(self.original, before)

    def test_completed_source_tail_is_not_reassigned_as_an_early_long_window(self):
        from ..frozen_physical_iti_study import declare_job as cadence_job
        source, _ = cadence_job(self.original, 'source-long-reset', rotation=0,
            cadence='long', reset_policy='reset_per_trial')
        before = deepcopy(source)
        for index in range(8):
            expected = self.job(index)
            observed = declare_job(source, 'balanced/a1', order_index=index,
                cadence='short', reset_policy='preserve_neuron_dynamics')
            self.assertEqual(observed, expected)
        self.assertEqual(source, before)
