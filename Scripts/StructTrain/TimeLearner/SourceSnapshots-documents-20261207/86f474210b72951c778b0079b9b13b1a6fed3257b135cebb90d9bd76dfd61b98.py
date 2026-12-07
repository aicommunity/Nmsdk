"""Bounded real legacy/native comparison against an immutable compiled SDK.

Each declared role runs in its own contained process. GTest success means that
the physical observations were saved, never Exact or scientific recognition.
The compiled fixture owns the actual scheduler and training dispatch.
"""
from pathlib import Path
import json
import os
import shutil
import sys
import threading
import time
import traceback


def audit_native_comparison_history(directory, result):
    """Audit the actual explicit-service export, including summary9 envelopes."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.candidate_window_archive_evidence import audit_candidate_window_recovery_archive
    directory = Path(directory)
    physical = audit_physical_model_data(load(directory/'native-physical-data.json'))
    summary = load(directory/'native-summary.json')
    require(summary['actual_model_revision'] == result['physical_model_revision'] and
            summary['outcome'] == result['training_status'], 'matched_training_summary_result_mismatch')
    history = summary
    if summary['schema_version'] == 9:
        require(summary['sha256'] == digest({k:v for k,v in summary.items() if k != 'sha256'}) and
                summary['closed_boundary'] is True and summary['controller_checkpoint'] is False and
                summary['restored_live_authority'] is False and summary['terminal_event'] is None and
                summary['terminal_journal'] == [], 'matched_training_terminal_summary_scope')
        history = summary['historical_summary']
        require(history['actual_model_revision'] == summary['actual_model_revision'] and
                history['model_epoch'] == summary['model_epoch'] == summary['transcript_model_epoch'],
                'matched_training_terminal_transition_requires_separate_audit')
    archive = load(directory/'native-measurement-archive.json')
    audit = audit_candidate_window_recovery_archive(archive, load(directory/'configuration.json'),
        runtime_plan=history['runtime_plan'], external_resolver=lambda relative: (directory/relative).read_bytes())
    scope = load(directory/'native-export-scope.json')
    require(scope['controller_version_property'] == result['controller_version_property'] == 1 and
            scope['configured_V2_execution'] is False and scope['portable_learned_state'] is False and
            scope['native_service_measurement_archive'] is True and scope['controller_checkpoint'] is False,
            'matched_training_export_scope_mismatch')
    return dict(physical_DATA_audit=physical, native_history_audit=audit, native_summary_schema=summary['schema_version'])


def run(request):
    request = Path(request).resolve(strict=True)
    C = request.parent
    q = json.loads(request.read_bytes())
    B, A, S, W = map(Path, (q[k] for k in ('base', 'actor', 'sdk_source', 'primary_output')))
    O = B/'readbacks'/q['job_id']
    if O.exists() or W.exists():
        raise ValueError('matched_training_output_already_exists')
    O.mkdir()
    W.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification
    from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.candidate_window_archive_evidence import audit_candidate_window_recovery_archive
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    pool = disk = lease = dl = thread = None
    stop = threading.Event()
    monitor_errors = []
    begun = time.monotonic()
    groups = []

    def require(value, reason):
        if not value:
            raise ValueError(reason)

    def load(path):
        return json.loads(Path(path).read_bytes())

    def write(name, value):
        return write_json_record(O/name, value, output_root=O)

    def guard():
        require(not monitor_errors and not (C/'cancel.request').exists() and
                time.monotonic()-begun < q['maximum_wall_seconds'], 'matched_training_cancel_wall_or_monitor')
        require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] and
                _allocated_output_bytes(O) <= 32*1024**2, 'matched_training_metadata_bound')
        require(shutil.disk_usage(W).free >= 32*1024**3 and
                _allocated_output_bytes(W) <= q['maximum_primary_bytes'], 'matched_training_primary_bound')
        pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl is not None:
            disk.heartbeat(dl['token'], ttl_seconds=1200)

    try:
        require(q['kind'] == 'timelearner_matched_legacy_native_training_job' and q['schema_version'] == 1,
                'matched_training_request_schema')
        require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
                file_record(Path(__file__).resolve())['sha256'] == q['controller_sha256'] and
                file_record(C/'matched-training-input.json')['sha256'] == q['input_sha256'],
                'matched_training_control_bytes_changed')
        group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
        require((group/'memory.max').read_text().strip() == str(1024**3) and
                (group/'memory.swap.max').read_text().strip() == '0', 'matched_training_controller_kernel_limits')
        _data_root(Path(q['data']))
        runtime_path = Path(q['runtime_manifest']['path'])
        require(file_record(runtime_path) == q['runtime_manifest'], 'matched_training_runtime_manifest_changed')
        runtime = load(runtime_path)
        verify_runtime(runtime)
        require(source_closure(S) == runtime['source_closure'], 'matched_training_source_binding_changed')
        scope = q.get('runtime_scope', 'additional_fixture')
        if scope == 'additional_fixture':
            require(runtime.get('additional_fixture_Git') == q['fixture_Git'],
                    'matched_training_additional_fixture_mismatch')
        elif scope == 'full_sdk':
            fixture = q['fixture_Git']
            require(fixture['path'] == 'Tests/Integration/Libraries/Test_PulseLib_MatchedTraining.cpp' and
                    fixture['commit'] == q['sdk_root_commit'] == runtime['source_closure']['root']['head'] and
                    file_record(S/fixture['path'])['sha256'] == fixture['sha256'],
                    'matched_training_full_SDK_fixture_mismatch')
        else:
            require(False, 'matched_training_runtime_scope')
        before = _source_snapshot(S, q['sdk_root_commit'])
        actor_before = _source_snapshot(A, q['actor_commit'])
        expected = set('TimeLearnerMatchedTraining.'+topology+normalization+role
                       for topology in ('Classic', 'Branch') for normalization in ('Ns', 'Rs')
                       for role in ('Legacy', 'Native'))
        regressions = {'TimeLearnerMatchedTraining.ClassicNsNativeClosedExport',
                       'TimeLearnerMatchedTraining.BranchRsNativeClosedExport'}
        require(0 < len(q['test_ids']) <= 8 and len(q['test_ids']) == len(set(q['test_ids'])) and
                (set(q['test_ids']) <= expected or set(q['test_ids']) <= regressions),
                'matched_training_declared_roles')
        require(shutil.disk_usage(W).free >= 32*1024**3+q['maximum_primary_bytes'],
                'matched_training_initial_primary_capacity')
        pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
        same_registry = Path(q['primary_registry']).resolve(strict=True) == (B/'resource-reservations.sqlite3').resolve(strict=True)
        if same_registry:
            require(W.stat().st_dev == B.stat().st_dev, 'matched_training_combined_registry_wrong_volume')
        else:
            disk = Reservations.open_existing(q['primary_registry'])
        resources = [dict(path=str(p), access=a) for p, a in
            ((A, 'read'), (S, 'read'), (C, 'read'), (runtime_path.parent, 'read'),
             (Path(runtime['executable']['path']).parent, 'read'), (O, 'write'))]
        if same_registry:
            resources.append(dict(path=str(W), access='write'))
        if q.get('recover_closed_export'):
            recovered = q['recover_closed_export']
            resources += [dict(path=recovered['directory'], access='read'),
                          dict(path=str(Path(recovered['native_gate']['path']).parent), access='read')]
        lease = pool.reserve(q['job_id'], resources, ttl_seconds=1200,
            demands=dict(slots=1, memory_bytes=9*1024**3,
                         disk_bytes=32*1024**2+(q['maximum_primary_bytes'] if same_registry else 0)))
        if not same_registry:
            dl = disk.reserve(q['job_id'], [dict(path=str(W), access='write')], ttl_seconds=1200,
                              demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write('reservations.json', dict(main=lease, primary=dl, primary_in_main_filesystem=same_registry))
        write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))

        def watch():
            while not stop.wait(10):
                try:
                    guard()
                except BaseException as error:
                    monitor_errors.append(repr(error))
                    for group in groups:
                        cancel = group.parent/'cancel.request'
                        if cancel.parent.is_dir() and not cancel.exists():
                            cancel.write_text('matched training owned monitor: '+repr(error)+'\n', 'utf8')
                    return

        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        if q.get('recover_closed_export'):
            recovered = q['recover_closed_export']; directory = Path(recovered['directory'])
            gate_path = Path(recovered['native_gate']['path'])
            require(file_record(gate_path) == recovered['native_gate'], 'recovered_export_gate_changed')
            gate = load(gate_path)
            require(gate['validity'] == 'valid' and gate['assertion_status'] == 'passed' and
                    gate['inventory']['expected'] == gate['inventory']['observed'] == 1 and
                    inspect(Path(recovered['contained']))['all_processes_closed'], 'recovered_export_not_closed_and_complete')
            inventory = {str(p):file_record(p) for p in directory.rglob('*') if p.is_file()}
            result = load(directory/'result.json')
            audit = audit_native_comparison_history(directory, result)
            require(inventory == {str(p):file_record(p) for p in directory.rglob('*') if p.is_file()} and
                    file_record(gate_path) == recovered['native_gate'], 'recovered_export_source_changed')
            write('recovered-closed-export-regression.json', dict(source=recovered, result=result,
                inventory=inventory, **audit, new_Native_calls=0, scientific_Train=False,
                original_postprocessing_failure_retained=True, all_processes_closed=True))
        results = []
        for test_id in q['test_ids']:
            guard()
            case = test_id.split('.')[-1]
            spec = dict(kind='timelearner_native_test_gate', schema_version=6,
                runtime_manifest=str(runtime_path), source_root=str(S), expected_test_ids=[test_id],
                maximum_wall_seconds=2160, asan_options='', cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=8*1024**3, tasks=64),
                data_inputs=[dict(name='matched-training-input.json', path=str(C/'matched-training-input.json'),
                    bytes=(C/'matched-training-input.json').stat().st_size,
                    sha256=file_record(C/'matched-training-input.json')['sha256'])],
                artifact_directories={key:'artifact-'+str(i) for i, key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
            require(supported_specification(spec), 'matched_training_native_request_invalid')
            spec_path = W/(case+'-specification.json')
            write_json_record(spec_path, spec, output_root=W)
            output = W/case
            groups.append(output/'process/contained')
            native = run_native_gate(spec_path, output)
            write(case+'-native-result.json', native)
            closed = inspect(output/'process/contained')
            require(closed['all_processes_closed'], 'matched_training_native_group_live')
            require(native['validity'] == 'valid' and native['assertion_status'] == 'passed' and
                    native['inventory']['expected'] == native['inventory']['observed'] == 1,
                    'matched_training_physical_observations_not_complete:'+case)
            reports = list((output/'native/matched-training').glob('*/*/result.json'))
            require(len(reports) == 1, 'matched_training_result_inventory')
            report_path = reports[0]
            result = load(report_path)
            regression = case.endswith('NativeClosedExport')
            native_role = case.endswith('Native') or regression
            require(result['role'] == ('native_service' if native_role else 'ordinary_legacy_dispatch') and
                    result['recognition_assessed'] is False and result['scientific_verdict'] is None,
                    'matched_training_role_or_verdict_changed')
            row = dict(test_id=test_id, native_gate=file_record(O/(case+'-native-result.json')),
                result_file=file_record(report_path), result=result, all_processes_closed=True)
            if native_role:
                row.update(audit_native_comparison_history(report_path.parent, result))
            row['scientific_Train'] = not regression
            results.append(row)
            write(case+('-accepted-closed-export-regression.json' if regression else '-accepted-Train-observations.json'), row)
            guard()
        require(_source_snapshot(S, q['sdk_root_commit']) == before and
                _source_snapshot(A, q['actor_commit']) == actor_before, 'matched_training_frozen_sources_changed')
        guard()
        write('terminal.json', dict(execution='completed', validity=('valid_complete_declared_Train_observations'
                if any(row['scientific_Train'] for row in results) else 'valid_complete_declared_closed_export_regressions'),
            cases=results, recognition_assessed=False, calibration_assessed=False,
            independent_restoration_complete=False, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
                                  no_automatic_Native_retry=True, scientific_verdict=None))
        raise
    finally:
        stop.set()
        if thread is not None:
            thread.join(timeout=15)
        closure = []
        for group in groups:
            try:
                closure.append(dict(path=str(group), state=inspect(group)))
            except BaseException as error:
                closure.append(dict(path=str(group), error=repr(error), all_processes_closed=False))
        closed = all(row.get('state', {}).get('all_processes_closed') is True for row in closure)
        write('final-closure.json', dict(groups=closure, all_processes_closed=closed))
        if closed:
            if dl is not None:
                disk.release(dl['token'], note='Declared matched Train groups closed; all primary observations retained')
            if lease is not None:
                pool.release(lease['token'], note='Declared matched Train groups closed; no recognition/Exact inferred')


if __name__ == '__main__':
    run(sys.argv[1])
