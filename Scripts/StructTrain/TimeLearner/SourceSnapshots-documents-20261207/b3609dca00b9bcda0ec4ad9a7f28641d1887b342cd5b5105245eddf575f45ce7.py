"""Windows adapter for the same finite inhibition jobs and scientific codec.

A same-source Linux gate is transferred as evidence, not as this runtime's
identity. Native cold graph equality and an actual whole-burst trace check on
Windows are required before one physical-first Train. No model is fabricated.
"""
from pathlib import Path
import csv
import ctypes
import gc
import json
import os
import shutil
import sys
import time
import traceback


def load(p):
    return json.loads(Path(p).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def run(request):
    C = Path(request).resolve(strict=True).parent; q = load(C/'request.json')
    B, A = Path(q['base']), Path(q['actor']); O = B/'jobs'/q['job_id']
    require(os.name == 'nt' and B in (Path('C:/Projects/TimeLearnerWorker'), Path('D:/Projects/TimeLearnerWorker'))
            and C == B/'controls'/q['job_id'] and not O.exists() and A.is_relative_to(B), 'inhibition_windows_scope')
    O.mkdir(); log = (O/'controller.log').open('x', encoding='utf8', buffering=1); sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True; sys.path.insert(0, str(A))
    from .runtime import file_record, source_closure
    from .process_runner import verify_runtime
    from .generated_metadata import write_json_record
    from .owned_python_job import _source_snapshot
    from .windows_stopped_recognition_study import _kernel
    from .windows_process import execute
    from .windows_cold_frequency_matrix import live_output_bytes
    from .native_gate import _environment
    from .native_cli import inspect_native_cli
    from .native_pipeline_worker import audit_execution, validate_job
    from .native_characterization import prepare_job
    from .physical_model_data_evidence import audit_physical_model_data
    from .inhibition_modes import scientific_matrix, audit_initial_state
    from .linux_inhibition_scientific import condition_record
    from .stock_gen_psi_matrix import _waveform_metrics
    import msvcrt

    def write(path, value):
        return write_json_record(path, value, output_root=O)

    api, kernel = _kernel(); whole = lock = None; groups_closed = True
    before = _source_snapshot(A, q['actor_commit']); started = time.monotonic(); last = [0.]

    def guard(_=None):
        if time.monotonic()-last[0] < 2:
            return
        last[0] = time.monotonic()
        require(not(C/'cancel.request').exists() and time.monotonic()-started < q['maximum_wall_seconds'],
                'inhibition_windows_cancel_or_wall_limit')
        require(shutil.disk_usage(B).free >= q['minimum_free_bytes'] and
                live_output_bytes(O) <= q['maximum_output_bytes'], 'inhibition_windows_disk_floor_or_output')

    try:
        from .inhibition_launch import windows_control_assets
        write(O/'control-assets-preflight.json', windows_control_assets(q, C))
        require(q['kind'] == 'timelearner_windows_finite_inhibition_train' and q['schema_version'] == 1 and
                file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
                file_record(Path(__file__).resolve()) == q['controller_module'], 'inhibition_windows_declaration')
        require(q['controller_memory_bytes'] == 4*1024**3 and q['native_memory_bytes'] == 8*1024**3 and
                q['maximum_output_bytes'] == 6*1024**3 and q['minimum_free_bytes'] == 32*1024**3,
                'inhibition_windows_explicit_resource_limits')
        memory = api.Memory(); memory.length = ctypes.sizeof(memory); api.check(api.memory_status(ctypes.byref(memory)))
        total = q['controller_memory_bytes']+q['native_memory_bytes']
        require(memory.available_physical >= total+2*1024**3 and
                shutil.disk_usage(B).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'inhibition_windows_resource_admission')
        whole = api.create_job(None, 'Local\\TimeLearner-Inhibition-'+q['job_id']); api.check(whole)
        limits = api.Limits(); limits.basic.flags = 0x2000|0x200|0x8|0x20
        limits.basic.processes = 128; limits.basic.priority = 0x4000; limits.job_memory = total
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        lock_path = B/'locks/worker.lock'; lock = lock_path.open('a+b'); lock.seek(0)
        if lock_path.stat().st_size == 0:
            lock.write(b'0'); lock.flush(); lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        write(O/'owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
        write(O/'admission.json', dict(whole_job_limits=api.limits(whole), host_lock=str(lock_path),
              available_RAM_bytes=memory.available_physical, concurrent_Console=1))
        require(file_record(C/'console-runtime.json')['sha256'] == q['runtime_sha256'] and
                file_record(C/'accepted-gate.json')['sha256'] == q['gate_sha256'], 'inhibition_windows_assets_changed')
        runtime = load(C/'console-runtime.json'); verify_runtime(runtime)
        closure = source_closure(Path(runtime['windows_source_root'])); gate = load(C/'accepted-gate.json')
        require(gate['validity'] == 'valid' and closure == runtime['source_closure'] == gate['compiled_source_closure'],
                'inhibition_windows_gate_compiled_sources_differ')
        write(O/'console-cli.json', inspect_native_cli(runtime, ['preflight','probe','train'], evidence_output=O/'cli'))
        plan_root = A/'Scripts/StructTrain/TimeLearner/specs/structural-inhibition-m4'; plan = load(plan_root/'matrix.json')
        jobs, _ = scientific_matrix({k:load(plan_root/v) for k,v in plan['source_files'].items()}, plan['run_prefix'])
        require(gate['case_job_sha256'] == plan['case_job_sha256'] and q['case_id'] in jobs,
                'inhibition_windows_case_outside_frozen_block')
        job = jobs[q['case_id']]; validate_job('train', job); write(O/'train-job.json', job)

        def native(phase, mode, job_path, wall):
            nonlocal groups_closed
            P = O/phase; P.mkdir(); guard(); groups_closed = False
            write(O/'progress.pending.json', dict(phase=phase, elapsed_seconds=time.monotonic()-started))
            os.replace(O/'progress.pending.json', O/'progress.json')
            with _environment({key:runtime['loader_environment'].get(key) for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
                result = execute(runtime, ['--app-ini', runtime['app_ini']['path'], '--timelearner-'+mode, str(job_path),
                    '--timelearner-output', str(P/'native')], Path(runtime['executable']['path']).parent, P/'process',
                    memory_bytes=q['native_memory_bytes'], maximum_processes=64, maximum_wall_seconds=wall,
                    lock_file=O/'inner-native.lock', cooperative_capture=True, cancel_file=C/'cancel.request', monitor=guard)
            write(P/'process-result.json', result)
            require(result['all_processes_closed'] and result.get('runtime_provenance') == 'loaded_files_captured',
                    'inhibition_windows_native_capture_or_closure:'+phase)
            groups_closed = True
            if mode != 'train':
                require(result['execution'] == 'completed', 'inhibition_windows_native_gate_failed:'+phase)
            return P, result

        P, _ = native('cold-state', 'preflight', O/'train-job.json', 900)
        write(P/'audit.json', audit_execution('preflight', P/'native', job))
        initial = load(P/'native/initial-state.json'); variant = 'Preinh2_5' if '-Preinh2_5-' in q['case_id'] else 'Gen'
        write(P/'readback.json', audit_initial_state(job, initial, variant))
        require(initial['identity']['sha256'] == gate['preflights'][q['case_id']]['model_revision'],
                'inhibition_windows_cold_graph_differs_from_Linux_gate')
        source_id = q['case_id'].replace('-Ns-', '-Rs-')
        require(source_id in gate['effects'], 'inhibition_windows_missing_declared_platform_trace_control')
        reference = C/'Linux-enabled-input0.csv'
        require(file_record(reference)['sha256'] == gate['effects'][source_id]['traces']['enabled0']['sha256'],
                'inhibition_windows_reference_trace_changed')
        probe = prepare_job(job, 0, q['job_id']+'/platform-control', maximum_wall_seconds=900)
        write(O/'platform-probe-job.json', probe)
        P, _ = native('platform-probe', 'probe', O/'platform-probe-job.json', 900)
        write(P/'audit.json', audit_execution('probe', P/'native', probe))
        def rows(path):
            with path.open(newline='', encoding='utf8') as stream:
                data = list(csv.reader(stream))
            return data[0], [[float(v) for v in row] for row in data[1:]]
        h1, r1 = rows(reference); h2, r2 = rows(P/'native/probe_trial_1.csv')
        require(h1 == h2, 'inhibition_windows_platform_channels_differ')
        comparison = _waveform_metrics(r1, r2, r2, r1)
        require(comparison['maximum_soma_difference'] <= 1e-12, 'inhibition_windows_platform_waveform_differs')
        write(P/'platform-comparison.json', dict(**comparison, tolerance=1e-12,
              scope='cold whole-burst input0 portability; original Train tolerances unchanged'))
        write(O/'condition.json', condition_record(job, initial, runtime,
              dict(native_memory_bytes=q['native_memory_bytes'], native_wall_seconds=q['native_wall_seconds'],
                   controller_memory_bytes=q['controller_memory_bytes'], maximum_primary_bytes=q['maximum_output_bytes'])))
        P, result = native('train', 'train', O/'train-job.json', q['native_wall_seconds'])
        snapshots = []
        for path in sorted((P/'native').glob('train_physical_model_data*.json')):
            snapshots.append(dict(file=file_record(path), audit=audit_physical_model_data(load(path))))
            gc.collect()
        require(snapshots, 'inhibition_windows_physical_DATA_missing')
        write(O/'physical-snapshots.json', dict(snapshots=snapshots, Native_execution=result['execution'],
              full_history_audit_complete=False, recognition_complete=False, scientific_verdict=None))
        require(_source_snapshot(A, q['actor_commit']) == before and
                source_closure(Path(runtime['windows_source_root'])) == closure, 'inhibition_windows_sources_changed')
        guard()
        write(O/'terminal.json', dict(execution='completed', validity='valid', case_id=q['case_id'],
              Native_execution=result['execution'], physical_snapshots=len(snapshots), all_Native_groups_closed=True,
              full_history_audit_complete=False, recognition_complete=False, primary_publication_complete=False,
              scientific_verdict=None))
    except BaseException as error:
        write(O/'failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True))
        raise
    finally:
        if lock is not None:
            lock.close()
        # The outer kill-on-close job remains live until this controller exits;
        # each Native result, not a Session0 lookup, proves its child closure.
        if whole is not None and groups_closed:
            write(O/'outer-group-final.json', dict(limits=api.limits(whole), controller_exiting=True,
                  Native_groups_closed=True))
