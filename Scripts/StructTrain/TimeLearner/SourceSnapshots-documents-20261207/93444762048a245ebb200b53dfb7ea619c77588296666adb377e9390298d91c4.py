"""Real Console/Live DATA4 recovery after an owned full-package write refusal.

Run only an explicitly declared validation job. Existing scientific processes,
their sources and runtimes are read-only. Successful diagnostic evaluation does
not reclassify the failed source process or supply missing training authority.
"""
from pathlib import Path
import argparse
import copy
import ctypes
import ctypes.wintypes
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
import traceback


def run(request):
    q = json.loads(Path(request).read_bytes())
    base, source, output = (Path(q[k]) for k in ('worker_root', 'source_root', 'output_root'))
    controls = Path(request).resolve(strict=True).parent
    if os.name != 'nt' or output.exists() or controls != base/'controls'/q['job_id']:
        raise ValueError('physical_first_write_gate_scope')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.runtime import (
        source_closure, file_record, runtime_content_identity, digest_json)
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job, audit_execution
    from Scripts.StructTrain.TimeLearner.native_gate import _environment
    from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    from Scripts.StructTrain.TimeLearner.windows_process import execute
    from Scripts.StructTrain.TimeLearner import prepared_physical_export as conversion
    from Scripts.StructTrain.TimeLearner import prepared_physical_evaluation as evaluation

    def require(value, reason):
        if not value:
            raise ValueError(reason)

    def load(path):
        return json.loads(Path(path).read_bytes())

    def write(name, value):
        return write_json_record(output/name, value, output_root=output)['file']

    def signed(value):
        value = copy.deepcopy(value)
        value.pop('sha256', None)
        value['sha256'] = sha(value)
        return value

    started = time.monotonic()
    last_guard = [0.]

    def guard(_=None):
        now = time.monotonic()
        if now-last_guard[0] < 2:
            return
        last_guard[0] = now
        require(not (controls/'cancel.request').exists(), 'physical_first_gate_cancelled')
        require(now-started < q['maximum_wall_seconds'], 'physical_first_gate_wall_budget')
        require(shutil.disk_usage(base).free >= q['minimum_free_bytes'], 'physical_first_gate_disk_floor')
        total = 0
        for path in output.rglob('*'):
            try:
                if path.is_file():
                    total += path.stat().st_size
            except FileNotFoundError:
                # The native writer atomically renames its own pending files.
                continue
        require(total <= q['maximum_output_bytes'], 'physical_first_gate_output_budget')

    try:
        require(q['kind'] == 'timelearner_windows_physical_first_write_gate' and q['schema_version'] == 1,
                'physical_first_gate_request')
        require(file_record(Path(__file__))['sha256'] == q['worker_sha256'], 'physical_first_gate_worker_changed')
        session = ctypes.wintypes.DWORD()
        require(ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)), 'session_unavailable')
        write('owner.json', dict(pid=os.getpid(), session_id=session.value, executable=sys.executable))
        api, kernel = _kernel()
        whole = api.create_job(None, 'Local\\TimeLearner-PhysicalFirst-'+q['job_id'])
        api.check(whole)
        limits = api.Limits()
        limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
        limits.basic.processes = 128
        limits.basic.priority = 0x4000
        limits.job_memory = q['aggregate_memory_bytes']
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        before = _source_snapshot(source, q['source_commit'])
        original_runtime = Path(q['test_runtime']['path'])
        require(file_record(original_runtime) == q['test_runtime'], 'accepted_test_runtime_changed')
        runtime = load(original_runtime)
        require(source_closure(source) == runtime['source_closure'], 'compiled_source_changed')
        runtime['executable'] = file_record(Path(runtime['executable']['path']).with_name('NeuroModelerConsole.exe'))
        require(runtime['executable'] == q['console_executable'], 'accepted_console_changed')
        runtime['loaded_process_files'] = None
        runtime['build_flags'] = dict(runtime['build_flags'], role='physical_first_closed_write_validation')
        runtime['runtime_identity'] = runtime_content_identity(runtime)
        runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
        runtime_record = write('console-runtime.json', runtime)
        verify_runtime(runtime)
        write('cli.json', inspect_native_cli(runtime,
            ['preflight', 'train', 'physical-model-export', 'physical-model-evaluate'], evidence_output=output))

        def native(label, mode, job_path, *, refuse_write=False, live=False):
            guard()
            retained = q.get('retained_native', {}).get(label)
            if retained is not None:
                require(not refuse_write, 'refusal_case_requires_actual_injection')
                directory = Path(retained['directory']).resolve(strict=True)
                require(directory.is_relative_to(base/'jobs') and not directory.is_relative_to(output),
                        'retained_native_output_scope')
                result_path = Path(retained['process']['path'])
                require(file_record(result_path) == retained['process'], 'retained_native_process_changed')
                result = load(result_path)
                require(result['execution'] == 'completed' and result['all_processes_closed']
                        and result['runtime_provenance'] == 'loaded_files_captured'
                        and result['cooperative_capture'] == 'completed', 'retained_native_incomplete')
                require(load(directory/'native/job.json') == load(job_path), 'retained_native_job_changed')
                retained_runtime = Path(retained['runtime']['path'])
                require(file_record(retained_runtime) == retained['runtime']
                        and load(retained_runtime)['runtime_identity'] == runtime['runtime_identity'],
                        'retained_native_runtime_changed')
                write(label+'-retained-source.json', retained)
                write(label+'-process.json', result)
                return directory, result
            directory = output/label
            directory.mkdir()
            native_output = directory/'native'
            stopped = threading.Event()
            arm = {}
            thread = None
            if refuse_write:
                def block_publication():
                    try:
                        until = time.monotonic()+120
                        while not stopped.is_set() and time.monotonic() < until:
                            if (native_output/'initial-state.json').is_file():
                                require(native_output.resolve(strict=True) == native_output,
                                        'refusal_output_alias')
                                names = ['train_learned_state.json', 'train_stopped_state.json']
                                if not live:
                                    names = [name+'.pending' for name in names]
                                for name in names:
                                    (native_output/name).mkdir(exist_ok=False)
                                arm.update(armed=True, names=names, monotonic_seconds=time.monotonic()-started,
                                           before_snapshot=not any(native_output.glob('train_physical_model_data*.json')))
                                return
                            stopped.wait(.002)
                        arm.update(armed=False, reason='initial_state_not_seen_before_monitor_closed')
                    except BaseException as error:
                        arm.update(armed=False, reason=repr(error), traceback=traceback.format_exc())
                thread = threading.Thread(target=block_publication, daemon=True)
                thread.start()
            try:
                with _environment({key: runtime['loader_environment'].get(key)
                                   for key in ('PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')}):
                    result = execute(runtime, ['--app-ini', runtime['app_ini']['path'],
                        '--timelearner-'+mode, str(job_path), '--timelearner-output', str(native_output)],
                        Path(runtime['executable']['path']).parent, directory/'process',
                        memory_bytes=q['native_memory_bytes'], maximum_processes=64,
                        maximum_wall_seconds=q['native_maximum_wall_seconds'],
                        lock_file=base/'locks/worker.lock', cooperative_capture=True,
                        cancel_file=controls/'cancel.request', monitor=guard)
            finally:
                stopped.set()
                if thread is not None:
                    thread.join(5)
                    require(not thread.is_alive(), 'refusal_monitor_not_closed')
            write(label+'-process.json', result)
            if refuse_write:
                write(label+'-write-refusal.json', arm)
                require(arm.get('armed') is True, 'full_package_write_refusal_not_armed')
            require(result['all_processes_closed'] and result['runtime_provenance'] == 'loaded_files_captured'
                    and result['cooperative_capture'] == 'completed', 'native_closure_or_capture_incomplete:'+label)
            return directory, result

        results = []
        for case in q['cases']:
            label = case['id']
            job_path = controls/case['job_file']
            require(file_record(job_path)['sha256'] == case['job_sha256'], 'declared_job_file_changed')
            job = load(job_path)
            validate_job('train', job)
            preflight, process = native(label+'-preflight', 'preflight', job_path)
            require(process['execution'] == 'completed', 'native_preflight_failed:'+label)
            write(label+'-preflight-audit.json', audit_execution('preflight', preflight/'native', job))
            directory, process = native(label, 'train', job_path,
                refuse_write=case['refuse_full_package_write'], live=case['live'])
            if case['refuse_full_package_write']:
                stderr = (directory/'process/stderr.log').read_text('utf8', errors='replace')
                require(process['execution'] == 'process_error' and process['returncode'] == 2
                        and 'job_artifact_exists_or_unwritable' in stderr,
                        'expected_full_package_write_refusal_not_observed:'+label)
                require(not (directory/'native/execution.json').exists(), 'failed_process_claimed_completion')
            else:
                require(process['execution'] == 'completed', 'healthy_control_failed:'+label)
                write(label+'-train-audit.json', audit_execution('train', directory/'native', job))
            snapshot = directory/'native/train_physical_model_data.json'
            require(snapshot.is_file(), 'physical_snapshot_missing_before_history_failure:'+label)
            data = load(snapshot)
            audited = audit_physical_model_data(data)
            require(data['schema_version'] == 4 and data['certificate'] is None, 'snapshot_has_false_training_authority')
            source_record = file_record(snapshot)
            convert_id = q['job_id']+'-'+label+'-convert'
            plan = dict(kind='timelearner_prepared_physical_conversion_plan', schema_version=2,
                worker_root=str(base), source_data=source_record, runtime_manifest=runtime_record,
                sdk_source=str(source), python_source=str(source), job_id=convert_id,
                controls=str(base/'controls'/convert_id), inputs=str(base/'jobs'/(convert_id+'-inputs')),
                output=str(base/'jobs'/convert_id), conversion_spec=dict(schema_version=1, mode='identity', resistance_bounds=[]),
                reference_amplitudes=[])
            retained_conversion = q.get('retained_conversion', {}).get(label)
            if retained_conversion is None:
                write(label+'-conversion-plan.json', plan)
                conversion.prepare_conversion(output/(label+'-conversion-plan.json'))
                conversion.run(Path(plan['controls']))
                converted = Path(plan['output'])/'native/model.json'
                conversion_terminal = file_record(Path(plan['output'])/'terminal.json')
            else:
                for record in retained_conversion.values():
                    require(file_record(Path(record['path'])) == record, 'retained_conversion_changed')
                converted = Path(retained_conversion['model']['path'])
                conversion_terminal = retained_conversion['terminal']
                completed = load(conversion_terminal['path'])
                converted_process = load(retained_conversion['process']['path'])
                require(completed['physical_roundtrip_verified'] and completed['native_process_completed']
                        and converted_process['execution'] == 'completed' and converted_process['all_processes_closed']
                        and converted_process['runtime_provenance'] == 'loaded_files_captured',
                        'retained_conversion_incomplete')
                write(label+'-retained-conversion.json', retained_conversion)
            frozen = load(converted)
            frozen_audit = audit_physical_model_data(frozen, frozen=True)
            require(frozen_audit['model_revision'] == audited['model_revision'], 'identity_conversion_changed_model')
            isi = list(job['configuration']['model']['initial_isi'])
            frequency = job['configuration']['model']['frequency_hz']
            trials = []
            for index, factor in enumerate((1., .5, .75, 1.25, 1.5, 2., 3., 4.)):
                pattern = list(isi)
                if index:
                    pattern[-1] *= factor
                duration = math.ceil((sum(pattern)+.2)*frequency)/frequency
                run_id = q['job_id']+'/'+label+'/recovered-frozen'
                trials.append(dict(run_id=run_id, trial_id=run_id+'/'+str(index), sample_id='sample-'+str(index),
                    label='target' if not index else 'foil', pattern_hash=sha(pattern), pattern_isi=pattern,
                    duration=duration, maximum_samples=math.ceil(duration*frequency)+4,
                    reset_policy='reset_per_trial', record_threshold_potential=True))
            eval_id = q['job_id']+'-'+label+'-evaluate'
            eval_job = dict(kind='timelearner_native_physical_model_evaluation_job', schema_version=1,
                owner_class=job['owner_class'], implementation_id=data['implementation_id'],
                maximum_model_ticks=sum(math.ceil(t['duration']*frequency)+2 for t in trials)+100,
                run_id=trials[0]['run_id'], coverage_policy='per_trial_windows',
                criterion=dict(id='post_anchor_target_whole_window_foil_v1', anchor='last_stimulus',
                               begin_offset=0., end_offset=None, reject_target_outside_window=True),
                trials=trials)
            eval_plan = dict(kind='timelearner_prepared_physical_evaluation_plan', schema_version=3,
                worker_root=str(base), job_id=eval_id, source_data=file_record(converted), runtime_manifest=runtime_record,
                sdk_source=str(source), worker_origin=str(source/'Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py'),
                execution_limits=dict(memory_bytes=q['native_memory_bytes'], maximum_wall_seconds=q['native_maximum_wall_seconds']),
                job=eval_job)
            write(label+'-evaluation-plan.json', eval_plan)
            evaluation.prepare(output/(label+'-evaluation-plan.json'))
            evaluation.run(base/'controls'/eval_id)
            evaluated = load(base/'jobs'/eval_id/'terminal.json')
            require(evaluated['complete_observations'] == 8 and evaluated['frozen_model_verified'] is True,
                    'recovered_evaluation_incomplete')
            require(file_record(snapshot) == source_record, 'retained_snapshot_changed')
            row = dict(id=label, live=case['live'], expected_write_refusal=case['refuse_full_package_write'],
                source_execution=process['execution'], source_returncode=process['returncode'], snapshot=source_record,
                model_revision=audited['model_revision'], conversion_terminal=conversion_terminal,
                evaluation_terminal=file_record(base/'jobs'/eval_id/'terminal.json'), counts=evaluated['counts'],
                complete_frozen_observations=8, source_execution_reclassified=False, training_certificate_transferred=False,
                scientific_verdict=None)
            results.append(row)
            write(label+'-accepted.json', row)
        for live in (False, True):
            paired = [r for r in results if r['live'] is live]
            require(len(paired) == 2 and len({r['model_revision'] for r in paired}) == 1,
                    'healthy_and_write_refusal_models_differ')
        require(_source_snapshot(source, q['source_commit']) == before, 'compiled_source_changed_during_gate')
        verify_runtime(runtime)
        write('terminal.json', dict(execution='completed', validity='valid', cases=results,
            expected_write_refusals=2, complete_frozen_observations=32,
            source_execution_reclassified=False, new_scientific_Train=False, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True))
        raise


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path, nargs='?',
                        default=Path(__file__).with_name('request.json'))
    run(parser.parse_args().request)
