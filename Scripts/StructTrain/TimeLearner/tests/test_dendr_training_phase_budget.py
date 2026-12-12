"""Wall allocation, byte-bound jobs and honest refusal of incomplete final work."""
import copy
import unittest

from Scripts.StructTrain.TimeLearner import dendr_training_phase_budget as budget
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def signed(value):
    return dict(value, sha256=digest(value))


class TrainingPhaseBudgetTests(unittest.TestCase):
    def setUp(self):
        self.policy = budget.profile()

    def test_nested_limits_preserve_24h_including_both_process_tails(self):
        p = self.policy
        self.assertEqual(p['total_seconds'], 86400)
        self.assertEqual(p['search_seconds']+p['startup_terminal_export_seconds'], p['training_process_seconds'])
        self.assertEqual(p['training_process_seconds']+p['postrestore_process_seconds'], p['total_seconds'])
        self.assertEqual(p['postrestore_internal_seconds']+p['postrestore_startup_export_seconds'], p['postrestore_process_seconds'])

    def test_larger_or_rebalanced_policy_is_explicitly_rejected(self):
        for key in ('search_seconds','training_process_seconds','total_seconds','postrestore_internal_seconds'):
            for delta in (-1, 1):
                with self.subTest(key=key,delta=delta):
                    changed = dict(self.policy); changed[key] += delta
                    with self.assertRaises(EvidenceError):budget.validate(changed)
        with self.assertRaises(EvidenceError):budget.validate(dict(self.policy, total_seconds=86400.))

    def test_numeric_lookalikes_cannot_enable_policy_flags(self):
        for key in ('automatic_retry','scientific_limits_increased'):
            with self.subTest(key=key):
                with self.assertRaises(EvidenceError):budget.validate(dict(self.policy,**{key:0}))

    def test_search_retiming_changes_no_physics_counts_tolerances_or_inputs(self):
        job = signed(dict(kind='timelearner_native_training_job', schema_version=1,
            configuration=dict(maximum_wall_seconds=86400.,
                model=dict(frequency_hz=20000,parameters=[1,2,3,4]),
                search=dict(maximum_probes=337,tolerances=dict(amplitude_absolute=1e-5,amplitude_relative=.05)),
                composite_measurement=dict(maximum_group_wall_seconds=1800.,maximum_total_primary_bytes=32*1024**3)),
            maximum_model_ticks=81920000,profile_archives=[dict(identity='source')]))
        original = copy.deepcopy(job)
        changed = budget.training_job(job,self.policy)
        self.assertEqual(job,original)
        self.assertEqual(changed['configuration']['maximum_wall_seconds'],75600.)
        self.assertNotEqual(changed['sha256'],job['sha256'])
        changed['configuration']['maximum_wall_seconds'] = original['configuration']['maximum_wall_seconds']
        changed['sha256'] = original['sha256']
        self.assertEqual(changed,original)

    def test_changed_input_digest_and_reapplication_are_rejected(self):
        job = signed(dict(kind='timelearner_native_training_job',configuration=dict(maximum_wall_seconds=86400.,
            composite_measurement=dict(maximum_group_wall_seconds=1800.))))
        invalid = copy.deepcopy(job); invalid['configuration']['maximum_wall_seconds']=5
        with self.assertRaises(EvidenceError):budget.training_job(invalid,self.policy)
        once = budget.training_job(job,self.policy)
        with self.assertRaises(EvidenceError):budget.training_job(once,self.policy)

    def test_postrestore_preserves_complete_two_pass_job_and_source(self):
        job = signed(dict(kind='timelearner_native_postrestore_probe_job',passes=2,restoration_pair=True,
            source_model_data=dict(original_references=[.1,.2,.3,.4]),maximum_model_ticks=1805001,
            maximum_wall_seconds=21600.))
        original = copy.deepcopy(job); changed = budget.postrestore_job(job,self.policy)
        self.assertEqual(job,original)
        self.assertEqual(changed['maximum_wall_seconds'],3300.)
        self.assertEqual({k:v for k,v in changed.items() if k not in ('sha256','maximum_wall_seconds')},
            {k:v for k,v in original.items() if k not in ('sha256','maximum_wall_seconds')})
        with self.assertRaises(EvidenceError):budget.postrestore_job(signed(dict(kind=job['kind'],passes=1,
            restoration_pair=False,maximum_wall_seconds=21600.)),self.policy)

    def test_outer_training_timer_cannot_restart_after_startup_or_export(self):
        self.assertEqual(budget.training_process_timeout(self.policy,100,100),82800)
        self.assertEqual(budget.training_process_timeout(self.policy,100,400),82500)
        self.assertEqual(budget.training_process_timeout(self.policy,100,82899),1)
        with self.assertRaises(EvidenceError):budget.training_process_timeout(self.policy,100,82900)

    def test_f60_requires_the_whole_hour_even_at_exact_boundary(self):
        admitted = budget.postrestore_admission(self.policy,100,82900,references_complete=True)
        self.assertTrue(admitted['admitted']); self.assertEqual(admitted['maximum_wall_seconds'],3600)
        for now in (82900.001,86499,86500,86501):
            with self.subTest(now=now):
                denied = budget.postrestore_admission(self.policy,100,now,references_complete=True)
                self.assertFalse(denied['admitted']); self.assertIsNone(denied['maximum_wall_seconds'])
                self.assertEqual(denied['status'],'not_run_insufficient_reserved_final_wall_budget')

    def test_early_search_does_not_inflate_f60_or_create_missing_references(self):
        self.assertEqual(budget.postrestore_admission(self.policy,100,101,references_complete=True)['maximum_wall_seconds'],3600)
        denied = budget.postrestore_admission(self.policy,100,101,references_complete=False)
        self.assertEqual(denied['status'],'not_run_original_references_incomplete')
        self.assertFalse(denied['admitted'])

    def test_nonfinite_reverse_and_boolean_clocks_are_rejected(self):
        for start,now in ((1,0),(0,float('nan')),(float('inf'),float('inf')),(False,1),(0,True)):
            with self.subTest(start=start,now=now):
                with self.assertRaises(EvidenceError):budget.postrestore_admission(self.policy,start,now,references_complete=True)

    def test_short_cycle_never_spends_archive_reserve_on_final_measurements(self):
        policy=budget.short_profile()
        self.assertEqual(budget.validate(policy),policy)
        self.assertEqual(policy['training_process_seconds']+policy['postrestore_process_seconds']+
            policy['archive_close_seconds'],7200)
        self.assertTrue(budget.postrestore_admission(policy,100,4900,references_complete=True)['admitted'])
        result=budget.postrestore_admission(policy,100,4900.001,references_complete=True)
        self.assertFalse(result['admitted'])
        self.assertEqual(result['status'],'not_run_insufficient_reserved_final_wall_budget')

    def test_short_cycle_early_exit_cannot_expand_final_or_use_absent_references(self):
        policy=budget.short_profile()
        self.assertEqual(budget.postrestore_admission(policy,100,101,references_complete=True)['maximum_wall_seconds'],1800)
        self.assertFalse(budget.postrestore_admission(policy,100,101,references_complete=False)['admitted'])
        self.assertEqual(budget.training_process_timeout(policy,100,400),4500)

    def test_short_policy_cannot_be_rebalanced_or_return_archiving_time_to_search(self):
        policy=budget.short_profile()
        for key in ('search_seconds','training_process_seconds','archive_close_seconds','postrestore_internal_seconds'):
            with self.subTest(key=key),self.assertRaises(EvidenceError):
                budget.validate(dict(policy,**{key:policy[key]+1}))
        with self.assertRaises(EvidenceError):budget.validate(dict(policy,archive_close_seconds=600.))


if __name__ == '__main__':unittest.main()
