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


def reuse_request():
    old=metadata()[0];q=deepcopy(old);q.update(schema_version=2,job_id=old['job_id']+'-reuse',python_root='f'*40)
    controls=BASE+'/controls/'+old['job_id'];prepared=BASE+'/jobs/'+old['job_id']+'-preparation'
    paths=dict(request=controls+'/request.json',outer_owner=controls+'/owner.json',
        preparation_owner=controls+'/preparation-process/owned-process.json',
        process_result=controls+'/preparation-process/result.json',process_request=controls+'/preparation-process/request.json',
        preparation_runtime=controls+'/preparation-runtime.json',outer_process_result=controls+'/preparation-process-result.json',
        full_primary_audit=prepared+'/full-primary-audit.json',physical_projection=prepared+'/physical-projection.json',
        physical_data=prepared+'/physical-model-DATA.json',bootstrap=controls+'/bootstrap.json',failure=controls+'/exception.json')
    q['prior_preparation']={k:record(p) for k,p in paths.items()}
    q['prior_preparation']['source_root']=dict(directory=BASE+'/source-python-prior',commit=old['python_root'])
    return q,old


def reuse_process_metadata():
    """Administrative request/exit tokens only, with no model or observation."""
    from ..runtime import runtime_content_identity,digest_json
    q,old=reuse_request();prior=q['prior_preparation'];source=prior['source_root']['directory']
    native=metadata()[-1]
    native.update(schema_version=2,app_ini=record(BASE+'/runtime/frozen/console.ini'),compiler=record(BASE+'/compiler/cl.exe'),
        resolved_libraries=[],loaded_process_files=None,source_closure={'Root':dict(head='d'*40,status='')},
        build_flags=dict(windows_backend_sha256='a'*64),loader_environment={},
        windows_backend=record(BASE+'/source-native/Scripts/StructTrain/TimeLearner/windows_process.py'))
    native['runtime_identity']=runtime_content_identity(native);native['runtime_fingerprint']=digest_json(native['runtime_identity'])
    helper=deepcopy(native);exe=record('C:/Python313/pythonw.exe')
    helper.update(executable=exe,compiler=exe,app_ini=prior['request'],resolved_libraries=[],loaded_process_files=None,
        windows_backend=record(source+'/Scripts/StructTrain/TimeLearner/windows_process.py'),
        build_flags=dict(native['build_flags'],role='closed_frequency_full_audit_projection_archive',python_source_root=old['python_root']))
    helper['runtime_identity']=runtime_content_identity(helper);helper['runtime_fingerprint']=digest_json(helper['runtime_identity'])
    outer=dict(pid=17344,executable=exe['path'],creation_filetime='134404146586207860')
    owner=dict(pid=18000,executable=exe['path'],creation_filetime='134404146586207900',
        job_name='Local\\TimeLearner-administrative-fixture',runtime_fingerprint=helper['runtime_fingerprint'],suspended_until_limits_applied=True)
    result=dict(kind='timelearner_windows_process_result',schema_version=1,execution='process_error',validity='valid',
        reason='nonzero_exit',returncode=1,all_processes_closed=True,child_resumed=True,
        runtime_provenance='loaded_files_captured',cooperative_capture='not_requested',job_name=owner['job_name'],
        observed_module_files=1,scientific_verdict=None)
    process_request=dict(runtime=helper,arguments=['-B','-m',subject.MODULE,'--primary-worker',prior['request']['path']],
        working_directory=source,memory_bytes=16*subject.GIB,maximum_processes=16,
        maximum_wall_seconds=old['preparation_wall_seconds'],job_name=owner['job_name'],
        cancel_file=BASE+'/controls/'+old['job_id']+'/cancel.request')
    bootstrap=dict(source=source,source_commit=old['python_root'])
    return q,old,outer,owner,result,process_request,helper,bootstrap,native


def reuse_phase_metadata():
    """Digest links only. This deliberately is NOT a physical DATA model."""
    q,_=reuse_request();job=metadata()[2];job['implementation_id']='administrative-link-fixture'
    job['sha256']=sha({k:v for k,v in job.items() if k!='sha256'});q['expected_job_sha256']=job['sha256']
    revision='3'*64;package_digest='2'*64
    execution=dict(completed_boundary=False,training_outcome='budget_exhausted',job_sha256=job['sha256'],
        model_revision=revision,package_sha256=package_digest,frequency_hz=20000)
    audit=dict(full_primary_audit_complete=True,process_and_named_group_closed=True,original_outcome_unchanged=True,
        pipeline_run_manifest_created=False,scientific_verdict=None,completed_boundary=False,training_outcome='budget_exhausted',
        source_package=record(MATRIX+'/Classic-Rs-20000Hz/native/train_stopped_state.json'),
        full_primary_audit=dict(completed_boundary=False,training_outcome='budget_exhausted',training_audit=dict(model_revision=revision)))
    data=dict(kind='metadata_links_only_not_a_physical_model',model_revision=revision,
        source_boundary=dict(sha256=package_digest,model_revision=revision),implementation_id=job['implementation_id'],
        certificate=None,conversion_record=None,configuration=dict(model=deepcopy(job['configuration']['model'])))
    data['sha256']=sha(data)
    projection=dict(kind='timelearner_physical_DATA_projection',schema_version=1,source=deepcopy(audit['source_package']),
        source_unchanged=True,source_history_retained_separately=True,source_training_evidence_checked=False,
        native_import_verified=False,training_certificate_transferred=False,calibration_confirmed=False,scientific_verdict=None,
        source_boundary=deepcopy(data['source_boundary']),model_revision=revision,physical_model_data_sha256=data['sha256'])
    return q,job,execution,audit,projection,data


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


class PriorPreparationReuse(unittest.TestCase):
    def test_digest_link_fixture_cannot_substitute_for_production_physical_DATA_audit(self):
        from ..physical_model_data_evidence import audit_physical_model_data
        args=reuse_phase_metadata()
        self.assertEqual(subject.validate_reuse_phases(*args),'3'*64)
        self.assertNotEqual(args[3]['source_package']['sha256'],args[5]['source_boundary']['sha256'])
        with self.assertRaises(EvidenceError):audit_physical_model_data(args[5],frozen=False)

    def test_file_hash_and_semantic_package_digest_are_not_interchangeable(self):
        args=list(reuse_phase_metadata());args[4]['source']['sha256']=args[5]['source_boundary']['sha256']
        with self.assertRaisesRegex(EvidenceError,'projection_semantic_binding'):subject.validate_reuse_phases(*args)
        args=list(reuse_phase_metadata());data=args[5]
        data['source_boundary']['sha256']=args[3]['source_package']['sha256']
        data['sha256']=sha({k:v for k,v in data.items() if k!='sha256'})
        args[4].update(source_boundary=deepcopy(data['source_boundary']),physical_model_data_sha256=data['sha256'])
        with self.assertRaisesRegex(EvidenceError,'projection_semantic_binding'):subject.validate_reuse_phases(*args)

    def test_unconfirmed_projection_cannot_claim_native_import_and_clock_change_cannot_be_resigned(self):
        args=list(reuse_phase_metadata());args[4]['native_import_verified']=True
        with self.assertRaisesRegex(EvidenceError,'projection_semantic_binding'):subject.validate_reuse_phases(*args)
        args=list(reuse_phase_metadata());args[5]['configuration']['model']['frequency_hz']=2000
        args[5]['sha256']=sha({k:v for k,v in args[5].items() if k!='sha256'})
        args[4]['physical_model_data_sha256']=args[5]['sha256']
        with self.assertRaisesRegex(EvidenceError,'DATA_clock_or_case_changed'):subject.validate_reuse_phases(*args)

    def test_schema2_names_all_prior_records_and_separate_source_commit(self):
        q,old=reuse_request();before=deepcopy(q)
        self.assertEqual(subject.validate_request(q),before)
        self.assertEqual(subject.validate_reuse_request(q,old),old)
        self.assertEqual(q,before);self.assertNotEqual(q['python_root'],old['python_root'])
        for version in (True,0,3,'2'):
            bad=deepcopy(q);bad['schema_version']=version
            with self.subTest(version=version),self.assertRaises(EvidenceError):subject.validate_request(bad)

    def test_schema1_cannot_silently_opt_into_reuse(self):
        q,_=reuse_request();q['schema_version']=1
        with self.assertRaisesRegex(EvidenceError,'request_schema'):subject.validate_request(q)
        q=request();q['schema_version']=2
        with self.assertRaisesRegex(EvidenceError,'request_schema'):subject.validate_request(q)

    def test_each_old_file_role_and_source_root_is_explicit_and_cannot_alias_new_output(self):
        q,_=reuse_request()
        for key in subject.PRIOR_RECORDS:
            bad=deepcopy(q);bad['prior_preparation'][key]['path']=BASE+'/jobs/foreign/'+key+'.json'
            with self.subTest(key=key),self.assertRaisesRegex(EvidenceError,'prior_'):subject.validate_request(bad)
        for edit in (lambda p:p.pop('failure'),lambda p:p.update(guess_previous=True),
                     lambda p:p['source_root'].update(commit=True),
                     lambda p:p['source_root'].update(directory=BASE+'/controls/'+q['job_id'])):
            bad=deepcopy(q);edit(bad['prior_preparation'])
            with self.assertRaises(EvidenceError):subject.validate_request(bad)

    def test_all_six_inputs_job_clock_case_and_queue_remain_exactly_original(self):
        q,old=reuse_request()
        for key in subject.RECORDS:
            bad=deepcopy(q);bad[key]['sha256']='1'*64
            with self.subTest(key=key),self.assertRaisesRegex(EvidenceError,'request_binding_changed'):
                subject.validate_reuse_request(bad,old)
        for key,value in (('case_name','Branch-Rs-20000Hz'),('expected_job_sha256','1'*64),
                          ('preparation_wall_seconds',3600),('native_queue',dict(mode='after_exact_matrix_controller',predecessor={}))) :
            bad=deepcopy(q);bad[key]=value
            with self.subTest(key=key),self.assertRaisesRegex(EvidenceError,'request_binding_changed'):
                subject.validate_reuse_request(bad,old)
        bad=deepcopy(q);bad['prior_preparation']['source_root']['commit']='1'*40
        with self.assertRaises(EvidenceError):subject.validate_reuse_request(bad,old)

    def test_closed_nonzero_python_helper_remains_nonzero_and_does_not_claim_native_authority(self):
        args=reuse_process_metadata();before=deepcopy(args)
        result=subject.validate_prior_process(*args)
        self.assertEqual(result['prior_process_execution'],'process_error')
        self.assertEqual(result['prior_process_returncode'],1)
        self.assertTrue(result['prior_process_outcome_unchanged'])
        self.assertNotIn('native_import_verified',result);self.assertEqual(args,before)
        self.assertNotEqual(args[6]['runtime_fingerprint'],args[8]['runtime_fingerprint'])

    def test_wrong_helper_module_working_tree_request_or_budgets_are_rejected(self):
        edits=(lambda a:a[5]['arguments'].__setitem__(2,'arbitrary.module'),
               lambda a:a[5]['arguments'].__setitem__(4,BASE+'/controls/other/request.json'),
               lambda a:a[5].update(working_directory=BASE+'/source-new'),
               lambda a:a[5].update(memory_bytes=8*subject.GIB),
               lambda a:a[5].update(maximum_processes=8),lambda a:a[5].update(maximum_wall_seconds=1),
               lambda a:a[5].update(job_name='Local\\TimeLearner-other'),
               lambda a:a[6]['app_ini'].update(sha256='1'*64),
               lambda a:a[6]['build_flags'].update(python_source_root='1'*40),
               lambda a:a[7].update(source_commit='1'*40))
        for i,edit in enumerate(edits):
            args=list(reuse_process_metadata());edit(args)
            with self.subTest(edit=i),self.assertRaises(EvidenceError):subject.validate_prior_process(*args)

    def test_incomplete_cancelled_uncaptured_or_native_capture_helper_is_rejected(self):
        for key,value in (('all_processes_closed',False),('validity','incomplete'),('child_resumed',False),
                          ('execution','cancelled'),('returncode',None),('runtime_provenance','not_started'),
                          ('cooperative_capture','completed'),('observed_module_files',0)):
            args=list(reuse_process_metadata());args[4][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(EvidenceError,'helper_result_not_closed'):
                subject.validate_prior_process(*args)

    def test_live_prior_supervisor_cannot_reach_snapshot_or_completed_phases(self):
        from .. import windows_stopped_recognition_study,owned_python_job
        args=reuse_process_metadata();q,old,outer,owner=args[:4]
        records=q['prior_preparation'];values={records['request']['path']:old,
            records['outer_owner']['path']:outer,records['preparation_owner']['path']:owner}
        with patch.object(subject,'_bound',side_effect=lambda r:Path(r['path'])),\
             patch.object(subject,'load',side_effect=lambda p:values[str(p).replace('\\','/')]),\
             patch.object(windows_stopped_recognition_study,'live',return_value=True),\
             patch.object(owned_python_job,'_source_snapshot') as snapshot,\
             patch.object(subject,'_group_closed') as group:
            with self.assertRaisesRegex(EvidenceError,'prior_preparation_still_live'):
                subject._prior_context(q,Mock(),Mock())
        snapshot.assert_not_called();group.assert_not_called()

    def test_prior_named_group_must_be_absent_even_when_existing_job_is_empty(self):
        api=Mock();kernel=Mock();kernel.OpenJobObjectW.return_value=123
        self.assertFalse(subject._group_closed(api,kernel,reuse_process_metadata()[3],absent_only=True))
        api.pids.assert_not_called();api.close.assert_called_once_with(123)

    def test_reuse_preparation_failure_cannot_fall_back_to_full_audit_projection_or_pack(self):
        from .. import native_pipeline_worker,physical_data_projection,windows_stopped_recognition_study,process_runner,runtime
        q,_=reuse_request()
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);controls=base/'controls';controls.mkdir();(base/'jobs').mkdir()
            prepared=base/'jobs'/(q['job_id']+'-preparation');prepared.mkdir();source=base/'actual-source';source.mkdir()
            native_runtime=dict(source_closure={'administrative_fixture':'no_execution'})
            def values(path):
                if str(path).replace('\\','/')==q['source_job']['path']:return {'administrative_fixture':'not_a_model'}
                if str(path).replace('\\','/')==q['runtime_manifest']['path']:return native_runtime
                raise AssertionError('Unexpected read before rejected reuse: '+str(path))
            with patch.object(subject,'_context',return_value=(q,base,controls,dict(sdk_source=str(base/'sdk')))),\
                 patch.object(subject,'_closed_source',return_value=source),\
                 patch.object(subject,'_bound',side_effect=lambda r:Path(r['path'])),patch.object(subject,'load',side_effect=values),\
                 patch.object(windows_stopped_recognition_study,'_kernel',return_value=(Mock(),Mock())),\
                 patch.object(process_runner,'verify_runtime'),patch.object(runtime,'source_closure',return_value=native_runtime['source_closure']),\
                 patch.object(subject,'_reuse_preparation',side_effect=EvidenceError('rejected prior artifact boundary')) as reuse,\
                 patch.object(native_pipeline_worker,'audit_execution') as audit,\
                 patch.object(physical_data_projection,'project_file') as project,patch.object(subject,'_pack') as pack:
                with self.assertRaisesRegex(EvidenceError,'rejected prior artifact boundary'):subject.primary_worker(controls/'request.json')
            reuse.assert_called_once();audit.assert_not_called();project.assert_not_called();pack.assert_not_called()
            self.assertEqual(list(prepared.iterdir()),[])

    def test_changed_source_execution_before_raw_rehash_cannot_copy_any_DATA(self):
        from .. import native_pipeline_worker
        q,_=reuse_request()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source';(source/'native').mkdir(parents=True);prepared=root/'prepared';prepared.mkdir()
            (source/'native/execution.json').write_text('{}',encoding='utf8')
            execution=dict(package_path='train_stopped_state.json');audit=dict(source_execution=record('D:/changed/execution.json'))
            with patch.object(subject,'_prior_context',return_value=({},{})),\
                 patch.object(subject,'_bound',side_effect=lambda r:Path(r['path'])),\
                 patch.object(subject,'load',side_effect=[audit,execution]),\
                 patch.object(native_pipeline_worker,'_artifact_records') as artifacts,\
                 patch.object(subject,'_copy_verified') as copied:
                with self.assertRaisesRegex(EvidenceError,'prior_audited_source_changed'):
                    subject._reuse_preparation(q,prepared,source,{}, {},Mock(),Mock())
            artifacts.assert_not_called();copied.assert_not_called();self.assertEqual(list(prepared.iterdir()),[])

    def test_production_raw_digest_failure_cannot_reach_DATA_copy_or_repeat_heavy_phases(self):
        from .. import native_pipeline_worker,physical_data_projection
        q,_=reuse_request();original_load=subject.load
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/q['case_name'];native=source/'native';native.mkdir(parents=True)
            prepared=root/'prepared';prepared.mkdir();package=native/'train_stopped_state.json'
            package.write_text('administrative byte-failure fixture; not a model',encoding='utf8')
            execution=dict(schema_version=6,package_path=package.name,artifacts=[
                dict(path=package.name,bytes=package.stat().st_size,sha256='0'*64)])
            (native/'execution.json').write_text(json.dumps(execution),encoding='utf8')
            receipt=source/'process-result.json';receipt.write_text('{}',encoding='utf8')
            closure=root/(q['case_name']+'-closed.json');closure.write_text('{}',encoding='utf8')
            audit=dict(source_execution=subject.file_record(native/'execution.json'),source_package=subject.file_record(package),
                source_native_owner=q['source_native_owner'],actual_process_result=subject.file_record(receipt),
                original_case_closure=subject.file_record(closure))
            def values(path):
                if str(path).replace('\\','/')==q['prior_preparation']['full_primary_audit']['path']:return audit
                return original_load(path)
            with patch.object(subject,'_prior_context',return_value=({},{})),\
                 patch.object(subject,'_bound',side_effect=lambda r:Path(r['path'])),patch.object(subject,'load',side_effect=values),\
                 patch.object(subject,'_copy_verified') as copied,patch.object(native_pipeline_worker,'audit_execution') as heavy,\
                 patch.object(physical_data_projection,'project_file') as projection:
                with self.assertRaisesRegex(EvidenceError,'pipeline_artifact_changed'):
                    subject._reuse_preparation(q,prepared,source,{}, {},Mock(),Mock())
            copied.assert_not_called();heavy.assert_not_called();projection.assert_not_called()
            self.assertEqual(list(prepared.iterdir()),[])

    def test_recheck_failure_after_wait_prevents_conversion_and_evaluation(self):
        from .. import windows_stopped_recognition_study,prepared_physical_export,prepared_physical_evaluation
        q,_=reuse_request()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);prepared=root/'prepared';prepared.mkdir();source=root/'source';(source/'native').mkdir(parents=True)
            package=source/'native/train_stopped_state.json';package.write_text('not a numerical model',encoding='utf8')
            (source/'native/execution.json').write_text('{}',encoding='utf8')
            data=prepared/'physical-model-DATA.json';data.write_text('not a numerical model',encoding='utf8')
            audit=dict(full_primary_audit_complete=True,source_execution=subject.file_record(source/'native/execution.json'),
                       source_package=subject.file_record(package))
            (prepared/'full-primary-audit.json').write_text(json.dumps(audit),encoding='utf8')
            (prepared/'physical-projection.json').write_text(json.dumps(dict(source=audit['source_package'],output=subject.file_record(data))),encoding='utf8')
            (prepared/'terminal.json').write_text(json.dumps(dict(validity='valid',administrative_failure_fixture=True)),encoding='utf8')
            with patch.object(windows_stopped_recognition_study,'_kernel',return_value=(Mock(),Mock())),\
                 patch.object(subject,'_closed_source',return_value=source),\
                 patch.object(subject,'_recheck_reused_preparation',side_effect=EvidenceError('pipeline_artifact_changed')) as recheck,\
                 patch.object(prepared_physical_export,'prepare_conversion') as conversion,\
                 patch.object(prepared_physical_evaluation,'prepare') as evaluation:
                with self.assertRaisesRegex(EvidenceError,'pipeline_artifact_changed'):
                    subject._run_native_sequence(q,root,root/'controls',{},prepared,guard=lambda:None,capacity=lambda value:None)
            recheck.assert_called_once();conversion.assert_not_called();evaluation.assert_not_called()


if __name__ == '__main__': unittest.main()
