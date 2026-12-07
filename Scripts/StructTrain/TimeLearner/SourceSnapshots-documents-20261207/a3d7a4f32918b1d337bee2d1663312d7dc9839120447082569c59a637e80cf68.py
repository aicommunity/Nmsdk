"""Four explicit cold frequency cases on an immutable owned Windows SDK.

Native preflight verifies every effective clock and the unchanged static graph
before the first Train. Full primary-history audits and recognition follow each
closed case separately; neither process exit nor a stopped state implies Exact.
"""
import argparse
from copy import deepcopy
import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def live_output_bytes(root):
    """Charge logical file bytes on Windows without POSIX st_blocks.

    Missing descendants are an expected atomic-rename race. A missing root,
    permission failure or other I/O failure still stops the owning job.
    """
    root=Path(root);root.stat();total=0
    def walk_error(error):
        if not(isinstance(error,FileNotFoundError)and error.filename is not None and Path(error.filename)!=root):
            raise error
    for directory,_,files in os.walk(root,followlinks=False,onerror=walk_error):
        for name in files:
            try:total+=(Path(directory)/name).lstat().st_size
            except FileNotFoundError:continue
    return total


def run(controls):
    sys.dont_write_bytecode = True
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    base = Path(q['worker_root']); out = Path(q['output']); sdk = Path(q['sdk'])
    assert os.name == 'nt' and __debug__ and base == Path('D:/Projects/TimeLearnerWorker')
    assert q['kind'] == 'timelearner_windows_cold_frequency_matrix' and type(q['schema_version']) is int and q['schema_version'] == 1
    assert controls.parent == base/'controls' and out.parent == base/'jobs' and not out.exists()
    assert type(q['maximum_output_bytes']) is int and 0 < q['maximum_output_bytes'] <= 64*1024**3
    assert q['minimum_free_bytes'] >= 32*1024**3 and q['maximum_wait_seconds'] <= 7200
    out.mkdir(); sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, build_flags, runtime_content_identity, digest_json
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel, live, task
    from Scripts.StructTrain.TimeLearner.windows_process import execute
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_gate import _environment
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution, validate_job
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    api, kernel = _kernel()
    write(out/'owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
    stop = threading.Event(); errors = []; monitor_thread = None
    started = time.monotonic(); current = [None]

    def progress(stage, **fields):
        pending = out/'progress.pending'
        write(pending, dict(stage=stage, UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), **fields))
        os.replace(pending, out/'progress.json')

    def native_monitor(state):
        assert not errors, errors
        assert not (out/'cancel.request').exists(), 'cold_frequency_cancel_requested'

    def monitor():
        while not stop.wait(10):
            try:
                assert time.monotonic()-started < q['maximum_worker_seconds'], 'cold_frequency_whole_worker_budget'
                assert shutil.disk_usage(base).free >= q['minimum_free_bytes'], 'cold_frequency_disk_floor'
                try:
                    used = live_output_bytes(out)
                except FileNotFoundError:
                    continue  # Atomic capture/progress renames are checked again next tick.
                assert used <= q['maximum_output_bytes'], 'cold_frequency_output_ceiling'
                assert not (out/'cancel.request').exists(), 'cold_frequency_cancel_requested'
            except BaseException as error:
                errors.append(str(error)); return

    try:
        assert shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes']
        frozen = out/'frozen-controls'; frozen.mkdir()
        request_record = file_record(controls/'request.json')
        write(frozen/'request.json', q)
        for row in q['control_files']:
            p = controls/row['name']
            assert p.is_file() and not p.is_symlink() and file_record(p)['sha256'] == row['sha256']
            shutil.copyfile(p, frozen/row['name'])
        for args in [('init', '-b', 'codex/'+out.name), ('config', 'user.name', 'TimeLearner worker'),
                     ('config', 'user.email', 'timelearner@localhost'), ('config', 'gc.auto', '0'),
                     ('config', 'maintenance.auto', 'false'), ('add', '.'),
                     ('commit', '-qm', 'Freeze four explicit window-v2 frequency jobs under the actual Windows background user')]:
            import subprocess
            subprocess.run(['git', '-C', str(frozen), *args], capture_output=True, check=True, timeout=180,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        write(out/'controls.json', dict(path=str(frozen), commit=subprocess.check_output(
            ['git', '-C', str(frozen), 'rev-parse', 'HEAD'], creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()))
        gate = Path(q['native_gate_output']); progress('wait-for-declared-native-gates')
        while True:
            assert time.monotonic()-started < q['maximum_wait_seconds'], 'cold_frequency_gate_wait_budget'
            owner = load(gate/'owner.json') if (gate/'owner.json').is_file() else None
            if owner is not None:
                assert owner == q['native_gate_owner'], 'cold_frequency_gate_replaced'
            if (gate/'failure.json').is_file():
                raise RuntimeError('cold_frequency_native_gate_failed')
            state = task(q['native_gate_task'])
            if owner is not None and not live(api, kernel, owner) and state['instances'] == 0 and (gate/'terminal.json').is_file():
                accepted = load(gate/'terminal.json')
                assert accepted['native_checks_passed'] and accepted['closed_build_audit_passed']
                assert {r['name']:r['observed'] for r in accepted['stages']} == {'policy':45, 'declarations-codecs':72, 'native34':34}
                write(out/'native-gates-accepted.json', dict(owner=owner, task=state, terminal=file_record(gate/'terminal.json')))
                break
            time.sleep(5)
        assert file_record(frozen/'frequency_comparison.py')['sha256'] == q['frequency_helper_sha256']
        spec = importlib.util.spec_from_file_location('bound_frequency_declarations', frozen/'frequency_comparison.py')
        frequency = importlib.util.module_from_spec(spec); spec.loader.exec_module(frequency)
        jobs = {}; expected_names = {topology+'-Rs-'+str(f)+'Hz' for topology in ['Classic','Branch'] for f in [2000,20000]}
        assert len(q['cases']) == 4 and {r['name'] for r in q['cases']} == expected_names
        for row in q['cases']:
            original = load(frozen/row['original_file']); job = load(frozen/row['job_file'])
            declared, intervention = frequency.declare_native_envelope_cold_job(original)
            expected, clock = frequency.retime_declared_cold_job(declared, row['frequency_hz'], job['configuration']['run_id'])
            assert job == expected and original['configuration']['model']['frequency_hz'] == 2000
            assert job['configuration']['search']['maximum_candidates_per_input'] == 8
            assert job['configuration']['maximum_wall_seconds'] == 32400
            assert job['configuration']['composite_measurement']['candidate_window_policy']['maximum_feature_terms'] == 4096
            assert job['configuration']['model']['branch'] == row['name'].startswith('Branch-')
            validate_job('train', job); jobs[row['name']] = job
            write(out/(row['name']+'-declared-interventions.json'), dict(window=intervention, clock=clock))
        audit = load(gate/'audit/audit.json'); runtime_root = Path(q['runtime']); cache = Path(q['cmake_cache'])
        assert audit['source_commit'] == q['source_commit'] and audit['verified_source_files'] == 5278
        assert load(gate/'audit/terminal.json')['audit_passed'] is True
        assert source_closure(sdk) == audit['source_closure']
        source_before = _source_snapshot(sdk, q['source_commit']); write(out/'source-before.json', source_before)
        import gzip
        with gzip.open(gate/'audit/runtime-files.json.gz', 'rb') as stream:
            inventory = json.load(stream)
        import Scripts.StructTrain.TimeLearner.windows_process as backend
        flags = build_flags(cache); backend_record = file_record(Path(backend.__file__))
        flags.update(role='cold_frequency_declared_envelope_v2', windows_backend_sha256=backend_record['sha256'])
        runtime = dict(schema_version=2, windows_source_root=str(sdk), source_closure=audit['source_closure'],
            executable=file_record(runtime_root/'NeuroModelerConsole.exe'), app_ini=file_record(runtime_root/'NeuroModelerConsole.ini'),
            compiler=file_record(Path(flags['CMAKE_CXX_COMPILER'])), build_flags=flags,
            resolved_libraries=[file_record(runtime_root/name) for name in sorted(inventory) if name.lower().endswith('.dll')],
            loaded_process_files=None, windows_backend=backend_record,
            loader_environment={key:os.environ.get(key) for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']})
        assert runtime['executable'] == audit['targets']['NeuroModelerConsole.exe']
        runtime['runtime_identity'] = runtime_content_identity(runtime); runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
        verify_runtime(runtime); write(out/'runtime.json', runtime)
        monitor_thread = threading.Thread(target=monitor, daemon=True); monitor_thread.start()
        identities = {}
        with _environment(runtime['loader_environment']):
            for row in q['cases']:
                name = row['name']; destination = out/(name+'-preflight'); destination.mkdir()
                progress('native-effective-frequency-preflight', case=name)
                result = execute(runtime, ['--app-ini',runtime['app_ini']['path'],'--timelearner-preflight',
                    str(frozen/row['job_file']),'--timelearner-output',str(destination/'native')], runtime_root, destination/'process',
                    memory_bytes=q['native_memory_bytes'], maximum_processes=64, maximum_wall_seconds=900,
                    lock_file=base/'locks/worker.lock', cooperative_capture=True, monitor=native_monitor)
                write(destination/'process-result.json', result)
                assert result['execution'] == 'completed' and result['all_processes_closed'] and result['runtime_provenance'] == 'loaded_files_captured'
                checked = audit_execution('preflight', destination/'native', jobs[name]); write(destination/'audit.json', checked)
                initial = load(destination/'native/initial-state.json')
                assert initial['training_started'] is False and initial['identity']['valid']
                nodes = initial['identity']['model']['nodes']; assert nodes and all(n['frequency_hz'] == str(row['frequency_hz']) for n in nodes)
                identities[name] = dict(identity=initial['identity'], parameters=initial['parameters'])
            for topology in ['Classic','Branch']:
                models = []
                for f in [2000,20000]:
                    identity = deepcopy(identities[topology+'-Rs-'+str(f)+'Hz'])
                    for node in identity['identity']['model']['nodes']:
                        node.pop('frequency_hz'); node['parameters'].pop('TimeStep', None)
                    models.append(dict(model=identity['identity']['model'], parameters=identity['parameters']))
                assert models[0] == models[1], 'cold_frequency_undeclared_static_physics_changed'
            write(out/'preflight-accepted.json', dict(all_four_effective_frequency_graphs_verified=True,
                static_physics_identical_except_explicit_clock_fields=True, training_started=False, identities=identities))
            closed = []
            for row in q['cases']:
                name = row['name']; destination = out/name; destination.mkdir(); current[0] = name
                job = jobs[name]; write(destination/'job.json', job)
                progress('native-cold-training', case=name, completed_cases=len(closed))
                result = execute(runtime, ['--app-ini',runtime['app_ini']['path'],'--timelearner-train',
                    str(frozen/row['job_file']),'--timelearner-output',str(destination/'native')], runtime_root, destination/'process',
                    memory_bytes=q['native_memory_bytes'], maximum_processes=64, maximum_wall_seconds=q['native_wall_seconds'],
                    lock_file=base/'locks/worker.lock', cooperative_capture=True, monitor=native_monitor)
                write(destination/'process-result.json', result); assert result['all_processes_closed']
                execution = load(destination/'native/execution.json') if (destination/'native/execution.json').is_file() else None
                initial = load(destination/'native/initial-state.json') if (destination/'native/initial-state.json').is_file() else None
                if execution is not None:
                    assert execution['sha256'] == digest({k:v for k,v in execution.items() if k != 'sha256'}) and execution['job_sha256'] == job['sha256']
                initial_verified = initial is not None and initial['training_started'] is False and dict(
                    identity=initial['identity'],parameters=initial['parameters']) == identities[name] and initial['configuration_sha256'] == digest(job['configuration'])
                ready = execution is not None and initial_verified and result['runtime_provenance'] == 'loaded_files_captured' and result['execution'] in ['completed','process_error']
                record = dict(case=name, execution=result['execution'], validity='pending_full_primary_audit' if ready else 'invalid_execution',
                    actual_Train_initial_graph_verified=initial_verified, native_execution=execution,
                    source_model_revision=initial['identity']['sha256'] if initial is not None else None,
                    full_primary_audit_complete=False, training_certificate_verified=False, scientific_verdict=None)
                write(out/(name+'-closed.json'), record); closed.append(record)
                verify_runtime(runtime); assert not errors
        assert _source_snapshot(sdk, q['source_commit']) == source_before
        assert file_record(controls/'request.json') == request_record
        assert all(file_record(controls/r['name'])['sha256'] == r['sha256'] for r in q['control_files'])
        write(out/'source-after.json', source_before)
        write(out/'terminal.json', dict(execution='completed', validity='pending_full_primary_audit', cases=closed,
            all_owned_native_groups_closed=True, full_primary_audit_complete=False, full_mode_matrix_accepted=False, scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), monitor_errors=errors,
            current_case=current[0], scientific_verdict=None))
        raise
    finally:
        stop.set()
        if monitor_thread is not None:
            monitor_thread.join(15)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controls', required=True)
    args=parser.parse_args()
    try:
        run(args.controls)
    except BaseException as error:
        # pythonw has no inherited console. Preserve imports/bootstrap failures
        # before run() has reached its normal owned-job exception boundary.
        q=load(Path(args.controls)/'request.json');out=Path(q['output'])
        if out.parent==Path('D:/Projects/TimeLearnerWorker/jobs')and out.is_dir()and not(out/'failure.json').exists():
            write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),stage='bootstrap',
                native_execution_attested=False,scientific_verdict=None))
        raise
