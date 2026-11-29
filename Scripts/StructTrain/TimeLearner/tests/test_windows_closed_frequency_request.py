"""Typed frequency followups reject false provenance and unfrozen Test inputs.

These are declaration/failure tests. Production numerical/native contracts are
covered by their own suites; no synthetic model is scored or exported here.
"""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from .. import windows_closed_frequency_recognition as subject
from ..model_identity import canonical_model_sha256 as sha
from ..native_evidence import EvidenceError


BASE = 'D:/Projects/TimeLearnerWorker'
MATRIX = BASE+'/jobs/Win8-Cold-frequency-envelope-v2-fr1621'


def record(path):
    return dict(path=path, sha256='a'*64, size=1024)


def request(case='Classic-Rs-20000Hz'):
    return dict(kind='timelearner_windows_closed_frequency_recognition', schema_version=1,
        job_id='classic-20k-actual-recognition', python_root='b'*40, worker_root=BASE,
        case_name=case, expected_job_sha256='c'*64,
        matrix_request=record(BASE+'/controls/frequency/request.json'),
        matrix_owner=record(MATRIX+'/owner.json'),
        source_job=record(MATRIX+'/frozen-controls/'+case+'.json'),
        source_native_owner=record(MATRIX+'/'+case+'/process/owned-process.json'),
        runtime_manifest=record(MATRIX+'/runtime.json'),
        stimulus_source=record(BASE+'/controls/stimulus/envelope.json'),
        archive_root='//10.245.1.17/Data/Nmsdk-StructTrainExpArchive',
        archive_marker=record('//10.245.1.17/Data/Nmsdk-StructTrainExpArchive/archive.root.json'),
        maximum_wait_seconds=72000, maximum_whole_seconds=180000,
        preparation_wall_seconds=7200, native_evaluation_wall_seconds=18000,
        maximum_primary_bytes=64*1024**3,
        native_queue=dict(mode='after_exact_matrix_controller', predecessor=None))


def metadata(case='Classic-Rs-20000Hz'):
    q = request(case); topology, frequency = subject.CASES[case]
    matrix = dict(kind='timelearner_windows_cold_frequency_matrix', schema_version=1,
        worker_root=BASE, output=MATRIX, sdk=BASE+'/sdk/frozen', runtime=BASE+'/runtime/frozen',
        source_commit='d'*40, cases=[dict(name=name, frequency_hz=f, job_file=name+'.json')
            for name, (_, f) in subject.CASES.items()])
    job = dict(kind='timelearner_native_training_job', schema_version=1, owner_class='owner',
        configuration=dict(schema_version=9, model=dict(frequency_hz=frequency,
            branch=topology == 'Branch', initial_isi=[.01, .02, .03]),
            stimulus_profile=dict(frequency_hz=frequency), composite_measurement=dict(
                candidate_window_policy=dict(schema_version=2,
                    policy_id='declared-native-envelope-window-v2', coordinate_mode='declared_native_frame_interval'))))
    job['sha256'] = sha(job); q['expected_job_sha256'] = job['sha256']
    runtime = dict(runtime_fingerprint='e'*64, windows_source_root=matrix['sdk'],
        executable=record(matrix['runtime']+'/NeuroModelerConsole.exe'))
    owner = dict(pid=432, executable=runtime['executable']['path'], creation_filetime='134404091798268939',
        job_name='Local\\TimeLearner-exact-native-group', runtime_fingerprint=runtime['runtime_fingerprint'],
        suspended_until_limits_applied=True)
    controller = dict(pid=13620, executable='C:/Python313/pythonw.exe', creation_filetime='134404086474335709')
    return q, matrix, job, owner, controller, runtime


class ClosedFrequencyRequest(unittest.TestCase):
    def test_explicit_D_tree_and_verified_share_are_preserved(self):
        q = request(); before = deepcopy(q)
        self.assertEqual(subject.validate_request(q), before)
        self.assertEqual(q, before)
        self.assertNotIn('X:', q['archive_root'])

    def test_all_four_cases_have_their_own_declaration(self):
        for case in subject.CASES:
            with self.subTest(case=case):
                self.assertEqual(subject.validate_request(request(case))['case_name'], case)

    def test_unknown_physics_template_or_count_overlays_are_rejected(self):
        for key in ('threshold', 'template', 'new_Train', 'normalization', 'source_full_audit'):
            with self.subTest(key=key), self.assertRaisesRegex(EvidenceError, 'request_schema'):
                subject.validate_request(dict(request(), **{key:1}))
        for kind in ('timelearner_windows_closed_training_recognition', 'timelearner_count_candidate_limit_training'):
            with self.subTest(kind=kind), self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(), kind=kind))

    def test_boolean_limits_and_an_underdeclared_whole_attempt_fail(self):
        for key, value in [('maximum_wait_seconds', True), ('maximum_primary_bytes', True),
                           ('preparation_wall_seconds', True), ('maximum_whole_seconds', 100000),
                           ('native_evaluation_wall_seconds', 36001)]:
            with self.subTest(key=key), self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(), **{key:value}))

    def test_relative_aliased_foreign_and_duplicate_input_roles_fail(self):
        for path in ('request.json', 'D:/Projects/TimeLearnerWorker/../other.json',
                     'C:/Projects/TimeLearnerWorker/request.json'):
            q = request(); q['source_job']['path'] = path
            with self.subTest(path=path), self.assertRaises(EvidenceError): subject.validate_request(q)
        q = request(); q['source_job'] = deepcopy(q['matrix_request'])
        with self.assertRaisesRegex(EvidenceError, 'duplicate_input_role'): subject.validate_request(q)
        for value in ([], 'Classic-Rs-1000Hz', 'Classic-Rs-20000Hz '):
            with self.subTest(case=value), self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(), case_name=value))

    def test_archive_marker_has_an_exact_separate_destination(self):
        q = request(); q['archive_marker']['path'] = '//different/share/archive.root.json'
        with self.assertRaisesRegex(EvidenceError, 'archive_marker'): subject.validate_request(q)
        q = request(); q['archive_root'] = BASE+'/archive'
        q['archive_marker']['path'] = q['archive_root']+'/archive.root.json'
        with self.assertRaisesRegex(EvidenceError, 'overlaps_worker'): subject.validate_request(q)

    def test_existing_queue_cannot_be_given_an_implicit_inter_case_handoff(self):
        q = request(); q['native_queue']['mode'] = 'after_case_exit'
        with self.assertRaisesRegex(EvidenceError, 'native_queue_contract'): subject.validate_request(q)
        q = request(); q['native_queue']['predecessor'] = dict(
            request=record(BASE+'/controls/previous/request.json'), owner=record(BASE+'/controls/previous/owner.json'))
        self.assertEqual(subject.validate_request(q), q)
        q['native_queue']['predecessor']['owner']['path'] = BASE+'/controls/other/owner.json'
        with self.assertRaisesRegex(EvidenceError, 'exact_native_predecessor'): subject.validate_request(q)


class ActualFrequencySource(unittest.TestCase):
    def validate(self, args):
        with patch('Scripts.StructTrain.TimeLearner.native_pipeline_worker.validate_job') as production:
            result = subject.validate_source_metadata(*args)
        production.assert_called_once_with('train', args[2])
        return result

    def test_real_frequency_layout_and_owner_roles_are_bound_without_count_case(self):
        for case in subject.CASES:
            args = metadata(case)
            with self.subTest(case=case):
                before = deepcopy(args); result = self.validate(args)
                self.assertEqual(result['frequency_hz'], subject.CASES[case][1])
                self.assertEqual(result['job_sha256'], args[0]['expected_job_sha256'])
                self.assertEqual(args, before)

    def test_missing_case_wrong_job_or_count_disguise_fails(self):
        edits = [lambda a:a[1].update(kind='timelearner_count_candidate_limit_training'),
                 lambda a:a[1]['cases'].pop(),
                 lambda a:a[0]['source_job'].update(path=MATRIX+'/different.json'),
                 lambda a:a[0].update(expected_job_sha256='0'*64),
                 lambda a:a[2]['configuration']['model'].update(frequency_hz=2000),
                 lambda a:a[2]['configuration']['composite_measurement']['candidate_window_policy'].update(schema_version=1)]
        for i, edit in enumerate(edits):
            args = metadata(); edit(args)
            with self.subTest(edit=i), self.assertRaises(EvidenceError): self.validate(args)

    def test_reused_owner_role_unknown_group_and_runtime_mismatch_fail(self):
        edits = [lambda a:a[3].update(pid=True),
                 lambda a:a[3].update(creation_filetime=134404091798268939),
                 lambda a:a[3].update(executable='NeuroModelerConsole.exe'),
                 lambda a:a[3].update(job_name='unknown'),
                 lambda a:a[3].update(runtime_fingerprint='0'*64),
                 lambda a:a[4].update(pid=a[3]['pid'], creation_filetime=a[3]['creation_filetime'])]
        for i, edit in enumerate(edits):
            args = metadata(); edit(args)
            with self.subTest(edit=i), self.assertRaises(EvidenceError): self.validate(args)


class ExactClosedOwner(unittest.TestCase):
    def test_backend_loaded_modules_are_read_as_a_strict_array(self):
        rows=[record(BASE+'/runtime/NeuroModelerConsole.exe'),record('C:/Windows/System32/kernel32.dll')]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'loaded-files.json';path.write_text(json.dumps(rows),encoding='utf8')
            self.assertEqual(subject.loaded_runtime_records(path),rows)

    def test_loaded_module_object_duplicates_or_corrupt_numbers_are_rejected(self):
        samples=[{},[],[record(BASE+'/runtime/NeuroModelerConsole.exe')]*2,
                 [dict(record(BASE+'/runtime/NeuroModelerConsole.exe'),size=True)]]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'loaded-files.json'
            for value in samples:
                path.write_text(json.dumps(value),encoding='utf8')
                with self.subTest(value=value), self.assertRaises(EvidenceError):subject.loaded_runtime_records(path)
            path.write_text('[{"path":"D:/x.dll","size":1,"size":2,"sha256":"'+'a'*64+'"}]',encoding='utf8')
            with self.assertRaises(EvidenceError):subject.loaded_runtime_records(path)

    def native_request(self):
        q, matrix, _, owner, _, runtime = metadata()
        output = MATRIX+'/'+q['case_name']
        request = dict(runtime=deepcopy(runtime), job_name=owner['job_name'],
            working_directory=matrix['runtime'], arguments=['--app-ini',runtime['executable']['path'].rsplit('/',1)[0]+'/NeuroModelerConsole.ini',
                '--timelearner-train',q['source_job']['path'],'--timelearner-output',output+'/native',
                '--timelearner-capture-directory',output+'/process'])
        runtime['app_ini'] = record(request['arguments'][1]); request['runtime'] = deepcopy(runtime)
        return request, runtime, owner, matrix, q['source_job']['path'], output

    def test_actual_cooperative_request_includes_its_exact_capture_directory(self):
        args = self.native_request(); before = deepcopy(args)
        subject.validate_native_process_request(*args)
        args[0]['arguments'][1::2] = [p.replace('/', '\\') for p in args[0]['arguments'][1::2]]
        subject.validate_native_process_request(*args)
        self.assertEqual(args[1:], before[1:])

    def test_prelaunch_arguments_missing_capture_or_extra_flags_are_rejected(self):
        for change in (lambda a:a[0]['arguments'].__delitem__(slice(6,None)),
                       lambda a:a[0]['arguments'].extend(['--extra','value']),
                       lambda a:a[0]['arguments'].__setitem__(6,'--different-capture')):
            args=self.native_request();change(args)
            with self.assertRaisesRegex(EvidenceError,'actual_native_request_changed'):
                subject.validate_native_process_request(*args)

    def test_wrong_capture_or_other_path_roles_do_not_match_the_closed_owner(self):
        for index in (1,3,5,7):
            args=self.native_request();args[0]['arguments'][index]='D:/Projects/other/changed.json'
            with self.subTest(index=index), self.assertRaisesRegex(EvidenceError,'actual_native_request_changed'):
                subject.validate_native_process_request(*args)
        args=self.native_request();args[0]['arguments'][7]=MATRIX+'/other/../'+args[-1].rsplit('/',1)[-1]+'/process'
        with self.assertRaises(EvidenceError):subject.validate_native_process_request(*args)

    def test_native_main_exit_does_not_hide_live_group_members(self):
        owner = metadata()[3]; api = Mock(); kernel = Mock()
        kernel.OpenJobObjectW.return_value = 123
        api.pids.return_value = [456]
        self.assertFalse(subject._group_closed(api, kernel, owner))
        kernel.OpenJobObjectW.assert_called_once_with(4, False, owner['job_name'])
        api.close.assert_called_once_with(123)

    def test_unobservable_job_is_not_reported_closed(self):
        owner = metadata()[3]; api = Mock(); kernel = Mock()
        kernel.OpenJobObjectW.return_value = 0
        with patch.object(subject.ctypes, 'get_last_error', return_value=5, create=True):
            with self.assertRaisesRegex(EvidenceError, 'job_observation_failed'):
                subject._group_closed(api, kernel, owner)
        with patch.object(subject.ctypes, 'get_last_error', return_value=2, create=True):
            self.assertTrue(subject._group_closed(api, kernel, owner))
        api.pids.assert_not_called(); api.close.assert_not_called()

    def test_live_native_owner_cannot_reach_package_or_projection(self):
        q, _, _, owner, _, _ = metadata()
        with patch.object(subject, '_bound', return_value='bound-owner'), \
             patch.object(subject, 'load', return_value=owner), \
             patch('Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study.live', return_value=True), \
             patch.object(subject, '_group_closed') as group:
            with self.assertRaisesRegex(EvidenceError, 'source_group_still_live'):
                subject._closed_source(q, dict(output=MATRIX+'/'+q['case_name']), Mock(), Mock())
        group.assert_not_called()


def stimulus():
    rows = []
    for i in range(8):
        pattern = [.01, .02, .03+i*.001]
        rows.append(dict(run_id='donor', trial_id='donor/'+str(i), sample_id='p'+str(i),
            label='target' if i == 0 else 'foil', pattern_hash=sha(pattern), pattern_isi=pattern,
            duration=2, maximum_samples=4005, reset_policy='reset_per_trial', record_threshold_potential=True))
    from ..physical_threshold_proposal import CRITERION
    return dict(job=dict(trials=rows, criterion=deepcopy(CRITERION)))


class FrozenEightPatternProtocol(unittest.TestCase):
    def test_actual_negative_calibration_statuses_preserve_original_threshold_without_candidate(self):
        for status, reason in [('nonseparable', 'no_strictly_lower_foil_maximum'),
                               ('unresolved', 'midgap_not_representable')]:
            proposal = dict(status=status, reason=reason, threshold=None); before = deepcopy(proposal)
            with self.subTest(status=status):
                route = subject.calibration_route(proposal, 100)
                self.assertEqual(route['calibration_status'], status)
                self.assertEqual(route['effective_threshold'], 100)
                self.assertIsNone(route['selected_threshold'])
                self.assertTrue(route['original_threshold_preserved'])
                self.assertFalse(route['threshold_candidate_created'])
                self.assertFalse(route['calibration_confirmed'])
                self.assertEqual(proposal, before)

    def test_unknown_status_or_a_candidate_hidden_in_negative_outcome_fails(self):
        for proposal in [dict(status='no_candidate', reason='', threshold=None),
                         dict(status='nonseparable', reason='no_strictly_lower_foil_maximum', threshold=99),
                         dict(status='unresolved', reason='unknown', threshold=None),
                         dict(status='candidate', reason='', threshold=None)]:
            with self.subTest(proposal=proposal), self.assertRaises(EvidenceError):
                subject.calibration_route(proposal, 100)

    def test_only_clock_capacity_and_run_identity_change_at_20k(self):
        for case in ('Classic-Rs-2000Hz', 'Classic-Rs-20000Hz'):
            q, _, source, _, _, _ = metadata(case)
            model = dict(implementation_id='native', configuration=deepcopy(source['configuration']))
            donor = stimulus(); before = deepcopy(donor)
            with self.subTest(case=case), patch('Scripts.StructTrain.TimeLearner.native_pipeline_worker.validate_job') as production:
                job = subject.evaluation_job(q, source, model, donor, 'frozen-test')
                frequency = subject.CASES[case][1]
                self.assertEqual(job['maximum_model_ticks'], 8*(2*frequency+4))
                for old, actual in zip(donor['job']['trials'], job['trials']):
                    self.assertEqual(actual['maximum_samples'], 2*frequency+5)
                    self.assertEqual({k:v for k,v in actual.items() if k not in ('run_id','trial_id','maximum_samples')},
                                     {k:v for k,v in old.items() if k not in ('run_id','trial_id','maximum_samples')})
                production.assert_called_once_with('physical-model-evaluate', job, (model,))
                self.assertEqual(donor, before)

    def test_incomplete_donor_unknown_capacity_or_changed_target_fails(self):
        q, _, source, _, _, _ = metadata()
        model = dict(configuration=deepcopy(source['configuration']))
        edits = [lambda s:s['job']['trials'].pop(),
                 lambda s:s['job']['trials'][1].update(sample_id='p0'),
                 lambda s:s['job']['trials'][0].update(pattern_isi=[.01, .02, .04]),
                 lambda s:s['job']['trials'][1].update(record_threshold_potential=False),
                 lambda s:s['job']['trials'][1].update(maximum_samples=42)]
        for i, edit in enumerate(edits):
            donor = stimulus(); edit(donor)
            with self.subTest(edit=i), self.assertRaises(EvidenceError):
                subject.evaluation_job(q, source, model, donor, 'baseline')

    def pair(self):
        model = dict(model_revision='f'*64, sha256='1'*64)
        rows = stimulus()['job']['trials']
        def actual(phase):
            trials = deepcopy(rows)
            for i, row in enumerate(trials): row.update(run_id=phase, trial_id=phase+'/'+str(i))
            return dict(model=deepcopy(model), job=dict(run_id=phase, trials=trials), metrics=dict(
                validity='valid', data_only=True, trials=[{} for _ in range(8)], model_revision=model['model_revision'],
                effective_threshold=.125, pooled_counts=dict(TP=1, TN=6, FP=1, FN=0)))
        return actual('confirmation'), actual('frozen-test')

    def test_Test_is_a_distinct_observation_with_frozen_DATA_and_no_certificate(self):
        confirmation, test = self.pair(); test['metrics']['pooled_counts'].update(TN=5, FP=2)
        actual = subject.frozen_binding(confirmation, test)
        self.assertEqual(actual['Test_counts']['FP'], 2)
        self.assertFalse(actual['independent_evaluation'])
        self.assertFalse(actual['calibration_certificate_transferred'])
        self.assertEqual(actual['physical_DATA_sha256'], test['model']['sha256'])

    def test_negative_calibration_Test_is_bound_to_baseline_without_invented_confirmation(self):
        baseline, test = self.pair()
        baseline['job']['run_id'] = 'baseline'
        result = subject.frozen_binding(baseline, test, reference_phase='baseline')
        self.assertEqual(result['frozen_reference_phase'], 'baseline')
        self.assertIsNone(result['confirmation_counts'])
        self.assertEqual(result['frozen_reference_counts'], baseline['metrics']['pooled_counts'])
        self.assertEqual(result['Test_counts'], test['metrics']['pooled_counts'])
        self.assertFalse(result['calibration_certificate_transferred'])

    def test_reused_confirmation_changed_threshold_graph_or_missing_trials_fails(self):
        edits = [lambda c,t:t['job'].update(run_id=c['job']['run_id']),
                 lambda c,t:t['model'].update(sha256='2'*64),
                 lambda c,t:t['metrics'].update(effective_threshold=.126),
                 lambda c,t:t['metrics']['trials'].pop(),
                 lambda c,t:t['job']['trials'][1].update(pattern_isi=[.01, .02, .1])]
        for i, edit in enumerate(edits):
            confirmation, test = self.pair(); edit(confirmation, test)
            with self.subTest(edit=i), self.assertRaises(EvidenceError): subject.frozen_binding(confirmation, test)


if __name__ == '__main__': unittest.main()
