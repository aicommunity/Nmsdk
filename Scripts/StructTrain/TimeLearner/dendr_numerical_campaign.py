"""Finite 16-case actual cold-graph admission on the isolated M40 worker.

No model tick or scientific Train is permitted. The immutable Native SDK and
the separately pinned reader are explicit dependencies; no SDK is overwritten.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

BASE = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
HOST = Path('/media/user/Data/TimeLearnerRefactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_numerical_campaign' and q['schema_version'] in (1, 2, 3, 4, 5)
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    group = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    if q['schema_version'] in (2, 4):
        # Queue preparation only: no SDK import, Native process or heavy read
        # occurs before the declared build is closed. The actual work below
        # acquires the ordinary shared Main slot and full quantity reservation.
        assert q['wait_for_build_job'] == ('m40-sdk-20261207-a2' if q['schema_version'] == 2 else 'm40-sdk-20261207-a4')
        assert q['maximum_build_wait_seconds'] == 3600
        build = BASE/'readbacks'/q['wait_for_build_job']; deadline = time.monotonic()+3600
        print('Waiting for the declared SDK build; no Native process started', flush=True)
        while True:
            observed = subprocess.run(['systemctl', '--user', 'show', 'dendr-timelearner2-'+q['wait_for_build_job'],
                '-p', 'LoadState', '-p', 'ActiveState'], capture_output=True, text=True, timeout=30)
            if observed.returncode == 0:
                state = dict(line.split('=', 1) for line in observed.stdout.splitlines() if '=' in line)
                if state.get('ActiveState') in ('inactive', 'failed') or state.get('LoadState') == 'not-found':break
            if time.monotonic() >= deadline:raise RuntimeError('dendr_admission_build_wait_budget_exhausted')
            time.sleep(10)
        terminal = json.loads((build/'terminal.json').read_bytes())
        assert terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and terminal['source_unchanged'] is True
        assert not (build/'failure.json').exists()
    sdk = Path(q['sdk']).resolve(strict=True); assert sdk.parent == BASE/'sdk'
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    reader_path = controls/'dendr_numerics.py'
    require(file_record(reader_path)['sha256'] == q['reader_sha256'], 'dendr_admission_reader_changed')
    spec = importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.dendr_numerics', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    runtime_path = Path(q['runtime_manifest']).resolve(strict=True); runtime = load(runtime_path)
    require(runtime_path.parent.parent == BASE/'readbacks' and source_closure(sdk) == runtime['source_closure'],
            'dendr_admission_source_runtime_mismatch')
    verify_runtime(runtime); before = source_closure(sdk)
    requests = Path(q['request_root']).resolve(strict=True)
    require(requests.parent == PRIMARY/'incoming', 'dendr_admission_request_scope')
    require(file_record(requests/'index.json')['sha256'] == q['request_index_sha256'], 'dendr_admission_index_changed')
    index = load(requests/'index.json')
    require(index['kind'] == 'dendr_timelearner2_numerical_admission_inputs' and index['schema_version'] == 1 and
            len(index['cases']) == 16 and index['scientific_trains'] == 0 and index['model_ticks_per_case'] == 0,
            'dendr_admission_finite_request')
    expected = {(m, n, c, f) for m in ('classic', 'branch') for n in ('ns', 'rs')
                for c in (1e-9, 25e-12) for f in (2000, 20000)}
    require({(r['method'], r['normalization'], r['capacity_f'], r['frequency_hz']) for r in index['cases'].values()} == expected,
            'dendr_admission_condition_coverage')
    reused = {}; repeated = set()
    deferred = set()
    if q['schema_version'] in (3, 4, 5):
        require(sdk.name == ('m40-sdk-20261207-a3' if q['schema_version'] == 3 else 'm40-sdk-20261207-a4') and
                q['previous_job'] == ('numerical-admission-unrun-20261207-a1' if q['schema_version'] == 5 else 'numerical-admission-20261207-a1'),
                'dendr_admission_resume_scope')
        previous = BASE/'readbacks'/q['previous_job']
        require(file_record(previous/'terminal.json')['sha256'] == q['previous_terminal_sha256'],
                'dendr_admission_previous_terminal_changed')
        old_terminal = load(previous/'terminal.json')
        require(old_terminal['execution'] == 'completed' and old_terminal['validity'] == 'incomplete' and
                not (previous/'failure.json').exists(), 'dendr_admission_previous_operation_invalid')
        old_runtime = load(BASE/'readbacks/m40-sdk-20261207-a2/NeuroModelerConsole-runtime.json')
        verify_runtime(old_runtime)
        require(source_closure(BASE/'sdk/m40-sdk-20261207-a2') == old_runtime['source_closure'],
                'dendr_admission_previous_sdk_changed')
        old_closures = load(previous/'native-closures.json')
        require(old_closures['all_processes_closed'], 'dendr_admission_previous_native_live')
        if q['schema_version'] == 5:
            require(old_terminal['declared_phase_completed'] and len(old_terminal['cases']) == 14 and
                    q['failed_job'] == 'numerical-admission-20261207-a2', 'dendr_admission_final_phase_scope')
            failed = BASE/'readbacks'/q['failed_job']
            require(file_record(failed/'terminal.json')['sha256'] == q['failed_terminal_sha256'],
                    'dendr_admission_failed_terminal_changed')
            failed_terminal = load(failed/'terminal.json')
            require(failed_terminal['validity'] == 'incomplete' and load(failed/'native-closures.json')['all_processes_closed'],
                    'dendr_admission_failed_phase_not_closed')
            repeated = {r['id'] for r in failed_terminal['cases'] if r['validity'] != 'valid'}
            require(repeated == set(old_terminal['deferred_previously_unverified_cases']), 'dendr_admission_pending_conditions_changed')
            for case_id in repeated:
                require(inspect(failed/'cases'/case_id/'process/contained')['all_processes_closed'], 'dendr_admission_failed_group_live')
        for old in old_terminal['cases']:
            case_id = old['id']; require(case_id in index['cases'], 'dendr_admission_previous_foreign_case')
            case = Path(old.get('reused_from', previous/'cases'/case_id)).resolve(strict=True)
            require(case in (BASE/'readbacks'/'numerical-admission-20261207-a1'/'cases'/case_id,
                             previous/'cases'/case_id), 'dendr_admission_reused_case_scope')
            require(inspect(case/'process/contained')['all_processes_closed'], 'dendr_admission_previous_group_live')
            if old['validity'] != 'valid':
                repeated.add(case_id); continue
            original = case.parent.parent/'input'/(case_id+'.json'); row = index['cases'][case_id]
            record = file_record(original)
            require((record['size'], record['sha256']) == (row['bytes'], row['sha256']),
                    'dendr_admission_previous_job_changed')
            process = load(case/'process/result.json')
            require(process['execution'] == 'completed' and process['runtime_provenance'] == 'loaded_files_captured' and
                    process['ownership_scope'] == 'bound_cgroup' and process['all_processes_closed'] and
                    permits_positive_audit(case/'process', process.get('operational_diagnostics')),
                    'dendr_admission_previous_process_not_verified')
            admission = reader.audit(case/'native', load(original))
            require(admission['numerical_status'] == old['numerical_status'] and
                    admission['model_revision'] == old['model_revision'], 'dendr_admission_previous_verdict_changed')
            reused[case_id] = dict(old, reused_from=str(case), original_native_runtime=old.get('original_native_runtime',
                'm40-sdk-20261207-a4' if q['schema_version'] == 5 else 'm40-sdk-20261207-a2'),
                                  independent_reaudit=True)
        require(len(reused) == (14 if q['schema_version'] == 5 else 5) and len(repeated) == 2,
                'dendr_admission_resume_expected_inventory')
        if q['schema_version'] == 4:
            # Prove the complete Console path on nine never-launched cases
            # before assigning any further slot to the two earlier failures.
            # These omissions are explicit unresolved conditions, not PASS.
            require(q['defer_previously_attempted_cases'] is True and
                    q['technical_repeat_authorizations'] == {}, 'dendr_admission_unrun_phase_scope')
            deferred = repeated.copy(); repeated.clear()
        require(set(q['technical_repeat_authorizations']) == repeated, 'dendr_admission_repeats_not_authorized')
        for case_id, reference in q['technical_repeat_authorizations'].items():
            from Scripts.StructTrain.TimeLearner.external_archive import resolve
            authorization = load(resolve(reference, context))
            require(authorization['kind'] == 'dendr_timelearner2_technical_repeat_authorization' and
                    authorization['schema_version'] == 1 and authorization['case_id'] == case_id and
                    authorization['previous_job'] == q.get('failed_job', q['previous_job']) and
                    authorization['replacement_job'] == q['job_id'] and authorization['slot'] in ((4, 5) if q['schema_version'] == 5 else (2, 3)) and
                    authorization['maximum_additional_native_executions'] == 1 and
                    authorization['scientific_trains'] == 0, 'dendr_admission_repeat_authorization_scope')
    output = BASE/'readbacks'/q['job_id']; require(not output.exists(), 'dendr_admission_new_output')
    require(shutil.disk_usage(BASE).free >= 68*GIB, 'dendr_admission_initial_space')
    output.mkdir()
    for name in ('input', 'cases', 'intents', 'failures'):(output/name).mkdir()
    registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3'); lease = None; rows = []; attempts = []
    last = [0.]
    def monitor(state=None):
        if time.monotonic()-last[0] < 10:return
        require(shutil.disk_usage(BASE).free >= 64*GIB and _allocated_output_bytes(output) <= 4*GIB,
                'dendr_admission_disk_budget')
        context.checked()
        if lease:registry.heartbeat(lease['token'], ttl_seconds=25200)
        last[0] = time.monotonic()
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (runtime_path.parent, 'read'), (requests, 'read'), (output, 'write'))],
            ttl_seconds=25200, demands=dict(slots=1, memory_bytes=3*GIB, disk_bytes=4*GIB))
        write(output/'reservation.json', lease)
        write(output/'analysis-source.json', dict(reader=file_record(reader_path), sdk_dependency_closure=before,
            controller_root_commit=q['controller_root_commit'], separate_reader_overlay=True))
        for case_id, row in sorted(index['cases'].items()):
            if case_id in reused:
                rows.append(reused[case_id]); continue
            if case_id in deferred:continue
            require(row['path'] == case_id+'.json' and '/' not in case_id and '\\' not in case_id,
                    'dendr_admission_case_path')
            original = requests/row['path']; binding = file_record(original)
            require((binding['size'], binding['sha256']) == (row['bytes'], row['sha256']), 'dendr_admission_input_changed')
            data = original.read_bytes(); local_job = output/'input'/row['path']
            with local_job.open('xb') as f:f.write(data)
            require(file_record(local_job)['sha256'] == binding['sha256'], 'dendr_admission_input_copy_changed')
            destination = output/'cases'/case_id; attempts.append(destination)
            write(output/'intents'/(case_id+'.json'), dict(case_id=case_id, job=file_record(local_job),
                maximum_model_ticks=0, maximum_scientific_trains=0, output=str(destination)))
            monitor()
            try:
                result = reader.run_case(local_job, runtime_path, destination, monitor=monitor)
                outcome = dict(id=case_id, validity='valid', numerical_status=result['numerical_status'],
                    model_revision=result['model_revision'], frequency_hz=result['frequency_hz'])
            except BaseException as error:
                failure = dict(error=str(error), exception_type=type(error).__name__, traceback=traceback.format_exc(),
                    scientific_verdict=None, native_repetition_authorized=False)
                write(output/'failures'/(case_id+'.json'), failure)
                outcome = dict(id=case_id, validity='unverified', error=str(error), frequency_hz=row['frequency_hz'])
            rows.append(outcome)
            write(output/'progress.pending', dict(completed=len(rows), declared=16, cases=rows))
            os.replace(output/'progress.pending', output/'progress.json')
            if sum(r['validity'] != 'valid' for r in rows) >= 2:break
        require(source_closure(sdk) == before, 'dendr_admission_sdk_changed'); verify_runtime(runtime)
        write(output/'terminal.json', dict(kind='dendr_timelearner2_numerical_campaign_result', schema_version=1,
            execution='completed', validity='valid' if len(rows) == 16 and all(r['validity'] == 'valid' for r in rows) else 'incomplete',
            cases=rows, declared_cases=16, actual_model_ticks=0, scientific_trains=0,
            reused_verified_cases=len(reused), new_native_cases=len(attempts),
            additional_technical_executions=len(repeated),
            deferred_previously_unverified_cases=sorted(deferred),
            declared_phase_completed=len(rows) == 16-len(deferred) and all(r['validity'] == 'valid' for r in rows),
            primary_publication='pending', neural_training_admitted=False, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), exception_type=type(error).__name__,
            traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        closed = True; closures = []
        for destination in attempts:
            directory = destination/'process/contained'
            if not (directory/'request.json').exists():continue
            try:
                state = inspect(directory); closed = closed and state['all_processes_closed']
                closures.append(dict(output=str(destination), state=state))
            except BaseException as error:closed = False; closures.append(dict(output=str(destination), error=str(error)))
        write(output/'native-closures.json', dict(all_processes_closed=closed, cases=closures))
        if lease and closed:registry.release(lease['token'], note='All cold numerical-admission groups closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
