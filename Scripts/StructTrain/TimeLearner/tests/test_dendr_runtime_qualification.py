"""Faults in coupled engineering metadata; no Native or scientific DATA fixtures."""
import copy
import unittest
from Scripts.StructTrain.TimeLearner.dendr_runtime_qualification import audit
from Scripts.StructTrain.TimeLearner.dendr_training_phase_budget import profile
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def documents():
    ids = ['Native/Case'+str(n) for n in range(581)]
    gates = dict(tests=581,scientific_Train_calls=0,new_runtime_admitted=False,all_passed=True,batch_sizes=[200,200,181],fixture_cases=10,
        Python_result=dict(tests=18,passed=18,returncode=0),cases=[dict(test_id=i,
            inventory=dict(expected=1,observed=1,failed_test_ids=[],assertion_status='passed',sha256='a'*64),
            closure=dict(all_processes_closed=True)) for i in ids])
    common = dict(execution='completed',validity='valid',source_unchanged=True,
        scientific_Train_calls=0,technical_retry_slots_consumed=0,new_runtime_admitted=False)
    loads = []
    for channels,trials in ((1,256),(1,2048),(4,256),(4,2048)):
        loads.append(dict(channels=channels,trials=trials,
            execution=dict(execution='completed',returncode=0,all_processes_closed=True,
                runtime_provenance='loaded_files_captured',ownership_scope='bound_cgroup'),
            resource_usage=dict(kind='timelearner_closed_cgroup_resource_usage',schema_version=2,
                includes_observer=True,observer_kept_cgroup_alive=True,
                kernel_values={'memory.peak':'12345','memory.events':'low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\noom_group_kill 0\n'}),
            audit=dict(kind='dendr_timelearner2_synthetic_payload_full_stream_audit',schema_version=1,
                trials=trials,channels=channels,frames=trials*30001,potential_values=trials*30001*channels,
                primary_encoding='zlib-rfc1950-base64-v1',all_blob_hashes_checked=True,
                all_synthetic_rows_and_channels_checked=True,valid_training_archive=False,
                scientific_model_export_qualified=False,native_model_calls=0)))
    passive = dict(common,qualification_581_rechecked=True,stream_contracts_passed=7,
        all_synthetic_values_checked=True,valid_training_archive=False,measurements=loads)
    cli = dict(common,failures=[],engineering_Train_launch_requests=2,cases=[])
    for identity,complete in (('partial-classic25-f20000',False),('search-branch480-f2000',True)):
        cli['cases'].append(dict(case_id=identity,execution='completed',validity='valid',
            production_cold_import_verified=True,package=dict(reference_complete=complete,
                reason='native_training_time_budget_exhausted'),final_windows=60 if complete else 0,
            F60_frequency_hz=2000 if complete else None,scientific_Train_calls=0,
            engineering_Train_CLI_calls=1,technical_retry_slots_consumed=0))
    maximum = dict(common,production_cold_import_verified=True,maximum_valid_export_qualified=True,
        F60_20000_qualified=True,actual_history=dict(groups=341,trials=2046,frames=61382046,reference_complete=True),
        final_windows=60,engineering_Train_CLI_calls=1,engineering_preflight_CLI_calls=1,
        cold_export_CLI_calls=1,F60_CLI_calls=1,source_file=dict(size=1024))
    return [gates,passive,cli,maximum,ids,profile()]


class RuntimeQualificationTests(unittest.TestCase):
    def reject(self, mutate):
        args = documents();mutate(args)
        with self.assertRaises(EvidenceError):audit(*args)

    def test_complete_metadata_does_not_admit_runtime_or_mutate_sources(self):
        args = documents();before = copy.deepcopy(args);result = audit(*args)
        self.assertEqual(args,before)
        self.assertTrue(result['metadata_requirements_satisfied'])
        self.assertFalse(result['runtime_admitted']);self.assertFalse(result['candidate_profile_admitted'])
        self.assertTrue(result['remaining']);self.assertEqual(result['Native_calls'],0)

    def test_partial_duplicate_or_foreign_gate_union_is_rejected(self):
        for change in (lambda a:a[0]['cases'].pop(),
                lambda a:a[0]['cases'][0].update(test_id=a[0]['cases'][1]['test_id']),
                lambda a:a[0]['cases'][0].update(test_id='Foreign/Case'),
                lambda a:a[0].update(tests=581.0),
                lambda a:a[0].update(batch_sizes=[200,200,180])):
            with self.subTest(change=change):self.reject(change)

    def test_XML_closure_Python_and_recorded_inputs_are_not_replaced_by_total(self):
        for change in (lambda a:a[0]['cases'][0]['inventory'].update(assertion_status='failed'),
                lambda a:a[0]['cases'][0]['inventory'].update(observed=0),
                lambda a:a[0]['cases'][0]['closure'].update(all_processes_closed=False),
                lambda a:a[0]['Python_result'].update(passed=17),
                lambda a:a[0]['Python_result'].update(returncode=False),
                lambda a:a[0].update(fixture_cases=9)):
            with self.subTest(change=change):self.reject(change)

    def test_missing_or_duplicate_four_channel_maximum_load_is_rejected(self):
        self.reject(lambda a:a[1]['measurements'].pop())
        self.reject(lambda a:a[1]['measurements'].__setitem__(3,copy.deepcopy(a[1]['measurements'][2])))

    def test_full_stream_counters_and_codec_must_match_declared_load(self):
        for change in (lambda a:a[1]['measurements'][3]['audit'].update(potential_values=1),
                lambda a:a[1]['measurements'][3]['audit'].update(frames=2048*30001-1),
                lambda a:a[1]['measurements'][3]['audit'].update(primary_encoding='base64'),
                lambda a:a[1]['measurements'][3]['audit'].update(all_blob_hashes_checked=1),
                lambda a:a[1].update(valid_training_archive=True)):
            with self.subTest(change=change):self.reject(change)

    def test_unbound_missing_or_OOM_kernel_evidence_is_rejected(self):
        for change in (lambda a:a[1]['measurements'][0]['execution'].update(ownership_scope='pid_only'),
                lambda a:a[1]['measurements'][0]['resource_usage']['kernel_values'].pop('memory.peak'),
                lambda a:a[1]['measurements'][0]['resource_usage']['kernel_values'].update({'memory.peak':str(12*1024**3+1)}),
                lambda a:a[1]['measurements'][0]['resource_usage']['kernel_values'].update({'memory.events':'oom 0\noom_kill 1\noom_group_kill 0\n'}),
                lambda a:a[1]['measurements'][0]['resource_usage']['kernel_values'].update({'memory.events':'oom 1\noom 0\noom_kill 0\noom_group_kill 0\n'})):
            with self.subTest(change=change):self.reject(change)
        # Reclaim/limit encounters alone are not new scientific failure criteria.
        args = documents();args[1]['measurements'][0]['resource_usage']['kernel_values']['memory.events'] = 'max 5\noom 0\noom_kill 0\noom_group_kill 0\n'
        self.assertTrue(audit(*args)['metadata_requirements_satisfied'])

    def test_CLI_requires_both_reference_stages_cold_import_and_exact_F60(self):
        for change in (lambda a:a[2]['cases'][0]['package'].update(reference_complete=True),
                lambda a:a[2]['cases'][0].update(final_windows=60),
                lambda a:a[2]['cases'][1].update(final_windows=59),
                lambda a:a[2]['cases'][1].update(production_cold_import_verified=False),
                lambda a:a[2]['cases'][1].update(F60_frequency_hz=20000),
                lambda a:a[2]['failures'].append(dict(error='lost_result'))):
            with self.subTest(change=change):self.reject(change)

    def test_real_maximum_history_cannot_be_substituted_by_passive_or_short_history(self):
        for change in (lambda a:a[3]['actual_history'].update(groups=340),
                lambda a:a[3]['actual_history'].update(frames=61382045),
                lambda a:a[3]['actual_history'].update(reference_complete=False),
                lambda a:a[3].update(F60_20000_qualified=False),
                lambda a:a[3].update(final_windows=59),
                lambda a:a[3]['source_file'].update(size=1024**3+1)):
            with self.subTest(change=change):self.reject(change)

    def test_phase_budget_expansion_and_premature_admission_are_rejected(self):
        self.reject(lambda a:a[5].update(search_seconds=86400))
        for index in (0,1,2,3):
            with self.subTest(index=index):self.reject(lambda a:a[index].update(new_runtime_admitted=True))


if __name__ == '__main__':unittest.main()
