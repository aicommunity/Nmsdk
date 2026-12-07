"""Protocol invariants on a real exported and evaluated saved model."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

from ..frozen_fourth_reset_control import condition, declare_job
from ..model_identity import canonical_model_sha256 as sha
from ..native_evidence import EvidenceError, load
from ..native_pipeline_worker import validate_job


class FrozenFourthResetControlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = load(Path(os.environ['TIMELEARNER_FOURTH_RESET_JOB']))
        cls.runtime = load(Path(os.environ['TIMELEARNER_FOURTH_RESET_RUNTIME']))

    def test_physics_threshold_and_training_target_stay_frozen(self):
        before = sha(self.original)
        job, design = declare_job(self.original, 'fourth-reset/test')
        self.assertEqual(job['source_model_data'], self.original['source_model_data'])
        self.assertFalse(design['training_performed'])
        self.assertFalse(design['threshold_selected'])
        job['trials'][1]['pattern_isi'][1] = .11
        self.assertEqual(sha(self.original), before)

    def test_both_complete_windows_include_two_seconds_after_the_delayed_input(self):
        job, _ = declare_job(self.original, 'fourth-reset/test')
        for trial in job['trials']:
            self.assertGreaterEqual(trial['duration']-sum(trial['pattern_isi'])-1/2000, 2)
            self.assertGreaterEqual(trial['maximum_samples'], trial['duration']*2000+2)
            self.assertEqual(trial['reset_policy'], 'reset_per_trial')
        self.assertGreaterEqual(job['maximum_model_ticks'],
                                sum(t['duration']*2000+2 for t in job['trials']))

    def test_original_positive_and_delayed_negative_are_unambiguous(self):
        job, _ = declare_job(self.original, 'fourth-reset/test')
        target, foil = job['trials']
        self.assertEqual((target['label'], foil['label']), ('target', 'foil'))
        self.assertEqual(target['pattern_isi'][:3], foil['pattern_isi'][:3])
        self.assertAlmostEqual(sum(target['pattern_isi'][1:]), .48)
        self.assertAlmostEqual(sum(foil['pattern_isi'][1:]), .96)
        self.assertNotEqual(target['sample_id'], foil['sample_id'])
        self.assertNotEqual(target['pattern_hash'], foil['pattern_hash'])
        self.assertTrue(validate_job('physical-model-evaluate', job,
                                   (job['source_model_data'],))['data_only'])

    def test_each_member_is_also_first_in_an_independently_initialized_job(self):
        forward, _ = declare_job(self.original, 'fourth-reset/forward')
        reverse, _ = declare_job(self.original, 'fourth-reset/reverse', order='foil_first')
        fields = ('sample_id', 'label', 'pattern_isi', 'pattern_hash', 'duration',
                  'maximum_samples', 'reset_policy', 'record_threshold_potential')
        self.assertEqual([{k:t[k] for k in fields} for t in forward['trials']],
                         list(reversed([{k:t[k] for k in fields} for t in reverse['trials']])))

    def test_attempt_names_do_not_change_condition_but_order_does(self):
        one, d1 = declare_job(self.original, 'fourth-reset/one')
        two, d2 = declare_job(self.original, 'fourth-reset/two')
        reverse, dr = declare_job(self.original, 'fourth-reset/three', order='foil_first')
        a = condition(one, d1, self.runtime)['condition_fingerprint']
        self.assertEqual(a, condition(two, d2, self.runtime)['condition_fingerprint'])
        self.assertNotEqual(a, condition(reverse, dr, self.runtime)['condition_fingerprint'])

    def test_actual_job_can_be_reconstructed_without_rewriting_observations(self):
        for order in ('target_first', 'foil_first'):
            job, _ = declare_job(self.original, 'fourth-reset/test', order=order)
            expected, _ = declare_job(job, job['run_id'], order=order)
            self.assertEqual(job, expected)

    def test_wrong_positive_pattern_and_unverified_orders_are_refused(self):
        changed = deepcopy(self.original)
        target = next(t for t in changed['trials'] if t['label'] == 'target')
        target['pattern_isi'] = [.01, .08, .16, .25]
        target['pattern_hash'] = sha(target['pattern_isi'])
        changed['sha256'] = sha({k:v for k,v in changed.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            declare_job(changed, 'fourth-reset/test')
        with self.assertRaisesRegex(EvidenceError, 'fourth_reset_order'):
            declare_job(self.original, 'fourth-reset/test', order='random')

    def test_mislabelled_collision_is_not_silently_overwritten(self):
        changed = deepcopy(self.original)
        foil = next(t for t in changed['trials'] if t['label'] == 'foil')
        foil['sample_id'] = 'fourth-reset-delayed-960ms'
        changed['sha256'] = sha({k:v for k,v in changed.items() if k != 'sha256'})
        with self.assertRaisesRegex(EvidenceError, 'fourth_reset_sample_identity_collision'):
            declare_job(changed, 'fourth-reset/test')
