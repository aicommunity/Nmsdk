"""Finite structural-inhibition graph/response gate and physical-first Train.

One declared host lease covers the controller and its separately contained
Console. Large outputs use a second, filesystem-bound disk lease. A gate does
not classify patterns; a Train result remains pending recognition/publication.
"""
from pathlib import Path
import argparse
import csv
import gc
import json
import os
import shutil
import sys
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def condition_record(job, initial, runtime, native_limits):
    """Use the production codec; attempt names/paths are not scientific factors."""
    from copy import deepcopy
    from .condition import CONDITION_ROLES, ConditionSpec, artifact
    c = deepcopy(job['configuration'])
    for key in ('run_id', 'sample_id', 'protocol_revision'):
        c.pop(key)
    model = c.pop('model'); search = c.pop('search')
    payloads = dict(
        algorithm=dict(owner=job['owner_class'], implementation=job['implementation_id'],
                       native_source_closure=runtime['source_closure']),
        model_spec=model, storage_profiles=dict(profiles=job['profile_archives']),
        initial_state=dict(semantic_model_sha256=initial['identity']['sha256']),
        training_plan=dict(configuration=c, search=search, calculate_mode=job['calculate_mode'],
                           structure_build_mode=job['structure_build_mode']),
        input_data=dict(initial_isi=model['initial_isi']),
        presentation_protocol=dict(training='native_burst', peak='assigned_impulse_maximum',
                                   ambiguity='merged_is_unresolved', dynamics='native_reset'),
        calibration_spec=dict(protocol='historical_same_matrix', real_threshold_confirmation=True),
        evaluation_spec=dict(matrix_samples=8, frozen_model=True, frozen_threshold=True,
                             heldout='separate_without_threshold_tuning'),
        execution_policy=dict(**native_limits, internal_concurrency=1),
        randomness_spec=dict(kind='deterministic_declared_source', independent_repeats=False))
    artifacts = {role:artifact(role, payloads[role]) for role in CONDITION_ROLES}
    condition = ConditionSpec(controller_version=2, amplitude_goal='captured_per_input',
                              **{role:artifacts[role]['sha256'] for role in CONDITION_ROLES})
    require(ConditionSpec.loads(condition.dumps()) == condition, 'inhibition_condition_roundtrip')
    condition.resolve({v['sha256']:v for v in artifacts.values()})
    return dict(condition=condition.to_object(), fingerprint=condition.fingerprint, artifacts=artifacts)


def run(request):
    request = Path(request).resolve(strict=True); C = request.parent; q = load(request)
    B, A, O, W = map(Path, (q['registry_root'], q['actor'], q['metadata_output'], q['primary_output']))
    require(sys.platform == 'linux' and q['kind'] == 'timelearner_finite_inhibition_scientific_job' and
            q['schema_version'] == 1 and q['operation'] in ('gate', 'train') and not O.exists() and
            not W.exists() and C == Path(q['control_root'])/'requests'/q['job_id'], 'inhibition_owned_scope')
    sys.path.insert(0, str(A))
    from .contained_runner import execute
    from .contained_process import inspect
    from .native_pipeline_worker import run_job, audit_execution, validate_job
    from .native_characterization import prepare_job
    from .physical_model_data_evidence import audit_physical_model_data
    from .owned_python_job import _allocated_output_bytes, _source_snapshot
    from .resource_reservations import Reservations
    from .runtime import applied_loader_environment, file_record, source_closure
    from .process_runner import verify_runtime
    from .generated_metadata import write_json_record
    from .inhibition_modes import scientific_matrix, unwired_control_job, audit_initial_state, audit_binding_only_pair
    from .stock_gen_psi_matrix import _waveform_metrics
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
            file_record(Path(__file__).resolve()) == q['controller_module'], 'inhibition_controller_binding')
    manifest_path = Path(q['runtime_manifest']['path'])
    require(file_record(manifest_path) == q['runtime_manifest'], 'inhibition_runtime_manifest_changed')
    runtime = load(manifest_path); verify_runtime(runtime)
    sdk = Path(q['sdk_source']); closure = source_closure(sdk)
    require(closure == runtime['source_closure'], 'inhibition_compiled_sources_changed')
    before = _source_snapshot(A, q['actor_commit'])
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
    from .inhibition_launch import controller_process_memory
    require((group/'memory.max').read_text().strip() == str(controller_process_memory(q)) and
            (group/'memory.swap.max').read_text().strip() == '0', 'inhibition_controller_kernel_limits')
    total_memory = q['controller_memory_bytes']+q['native_memory_bytes']
    main = Reservations.open_existing(B/'resource-reservations.sqlite3')
    disk = Reservations.open_existing(q['primary_registry'])
    require(total_memory <= main.inspect()['capacity']['memory_bytes'] and
            q['maximum_primary_bytes'] <= disk.inspect()['capacity']['disk_bytes'] and
            shutil.disk_usage(W.parent).free >= q['minimum_primary_free_bytes']+q['maximum_primary_bytes'],
            'inhibition_resource_admission')
    mem = {k:int(v.split()[0])*1024 for k,v in
           (line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())}
    require(mem['MemAvailable'] >= total_memory+2*1024**3, 'inhibition_host_memory_admission')
    O.mkdir(parents=True); W.mkdir(parents=True)
    log = (W/'controller.log').open('x', encoding='utf8', buffering=1); sys.stdout = sys.stderr = log
    lease = dl = None; groups = []; started = time.monotonic(); last = [0.]

    def write(path, value):
        return write_json_record(path, value, output_root=W if path.is_relative_to(W) else O)

    def guard(_=None):
        if time.monotonic()-last[0] < 2:
            return
        last[0] = time.monotonic()
        require(not (C/'cancel.request').exists() and time.monotonic()-started < q['maximum_wall_seconds'],
                'inhibition_cancel_or_controller_wall_limit')
        require(shutil.disk_usage(W).free >= q['minimum_primary_free_bytes'] and
                shutil.disk_usage(O).free >= q['minimum_metadata_free_bytes'] and
                _allocated_output_bytes(W) <= q['maximum_primary_bytes'] and
                _allocated_output_bytes(O) <= 4*1024**2, 'inhibition_disk_floor_or_output_bound')
        if lease is not None:
            main.heartbeat(lease['token'], ttl_seconds=1200)
        if dl is not None:
            disk.heartbeat(dl['token'], ttl_seconds=1200)

    def progress(phase):
        write(O/'progress.pending.json', dict(phase=phase, elapsed_seconds=time.monotonic()-started))
        os.replace(O/'progress.pending.json', O/'progress.json')

    policy = dict(kind='timelearner_native_process_policy', schema_version=1, backend='bound_cgroup',
                  memory_bytes=q['native_memory_bytes'], tasks=64, cooperative_capture=True)

    def checked(mode, job, name):
        guard(); progress(name)
        job_path = W/(name+'-job.json'); write(job_path, job)
        output = W/name; groups.append(output/'process/contained')
        result = run_job(mode, job_path, None, manifest_path, output, 900,
                         process_policy=policy, monitor=guard)
        require(result['execution'] == 'completed' and result['validity'] == 'valid' and
                load(output/'process/result.json')['all_processes_closed'], 'inhibition_native_gate_failed:'+name)
        return output, result

    try:
        lease = main.reserve(q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((A,'read'), (C,'read'), (sdk,'read'), (Path(runtime['executable']['path']).parent,'read'), (O,'write'))],
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=total_memory, disk_bytes=4*1024**2))
        dl = disk.reserve(q['job_id'], [dict(path=str(W), access='write')], ttl_seconds=1200,
                          demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write(O/'reservations.json', dict(main=lease, primary=dl))
        write(O/'owner.json', dict(pid=os.getpid(), unit=q['unit'],
              start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
              boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
        plan_root = A/'Scripts/StructTrain/TimeLearner/specs/structural-inhibition-m4'
        plan = load(plan_root/'matrix.json')
        jobs, declaration = scientific_matrix({k:load(plan_root/v) for k,v in plan['source_files'].items()},
                                              plan['run_prefix'])
        require({k:v['sha256'] for k,v in jobs.items()} == plan['case_job_sha256'], 'inhibition_frozen_jobs_changed')
        write(W/'declaration.json', declaration)
        if q['operation'] == 'gate':
            require(q['case_ids'] == list(jobs), 'inhibition_gate_exact20')
            states = {}; reports = {}; effects = {}
            for case_id, job in jobs.items():
                P, result = checked('preflight', job, 'preflight-'+case_id)
                state = load(P/'native/initial-state.json')
                variant = 'Preinh2_5' if '-Preinh2_5-' in case_id else 'Gen'
                reports[case_id] = audit_initial_state(job, state, variant)
                states[case_id] = state
            controls = [k for k in jobs if '-Rs-' in k and not k.endswith('-off')]
            require(len(controls) == 8, 'inhibition_effect_control_population')
            for case_id in controls:
                job = jobs[case_id]; variant = 'Preinh2_5' if '-Preinh2_5-' in case_id else 'Gen'
                unwired = unwired_control_job(job, job['configuration']['run_id']+'/unwired')
                P, _ = checked('preflight', unwired, 'unwired-'+case_id)
                state = load(P/'native/initial-state.json'); audit_initial_state(unwired, state, variant)
                pair = audit_binding_only_pair(job, states[case_id], state)
                rows = {}; records = {}
                for label, source in (('enabled',job), ('unwired',unwired)):
                    for repeat in range(2):
                        name = 'response-'+case_id+'-'+label+'-'+str(repeat)
                        probe = prepare_job(source, 0, name, maximum_wall_seconds=900)
                        P, _ = checked('probe', probe, name)
                        execution = load(P/'native/execution.json')
                        require(execution['observation_complete'] is True and execution['model_unchanged'] is True,
                                'inhibition_response_not_complete:'+name)
                        observed = load(P/'native/initial-state.json')['identity']
                        require(observed == (states[case_id] if label == 'enabled' else state)['identity'],
                                'inhibition_probe_initial_identity_changed:'+name)
                        with (P/'native/probe_trial_1.csv').open(newline='', encoding='utf8') as stream:
                            data = list(csv.reader(stream))
                        require(data[0] == ['time','stimulus']+['soma'+str(i) for i in range(1 if job['configuration']['model']['branch'] else 4)],
                                'inhibition_waveform_channels')
                        rows[label,repeat] = [[float(v) for v in row] for row in data[1:]]
                        records[label+str(repeat)] = file_record(P/'native/probe_trial_1.csv')
                effect = _waveform_metrics(rows['unwired',0], rows['enabled',0], rows['enabled',1], rows['unwired',1])
                effects[case_id] = dict(pair=pair, waveform=effect, traces=records, active_input=0,
                                       scope='whole burst of input0; not convergence or recognition')
                write(W/('effect-'+case_id+'.json'), effects[case_id])
            require(all(e['waveform']['numerical_response_difference'] for e in effects.values()),
                    'inhibition_factor_effect_unconfirmed_in_declared_controls')
            write(W/'accepted-gate.json', dict(execution='completed', validity='valid', preflights=reports,
                effects=effects, native_calls=60, case_job_sha256=plan['case_job_sha256'],
                compiled_source_closure=closure, runtime_fingerprint=runtime['runtime_fingerprint'],
                recognition_assessed=False, scientific_verdict=None))
            result = dict(gate=file_record(W/'accepted-gate.json'), native_calls=60)
        else:
            gate_path = Path(q['accepted_gate']['path'])
            require(file_record(gate_path) == q['accepted_gate'], 'inhibition_accepted_gate_changed')
            gate = load(gate_path)
            require(gate['validity'] == 'valid' and gate['case_job_sha256'] == plan['case_job_sha256'] and
                    gate['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
                    gate['compiled_source_closure'] == closure and len(q['case_ids']) == 1 and
                    q['case_ids'][0] in jobs, 'inhibition_train_not_covered_by_gate')
            case_id = q['case_ids'][0]; job = jobs[case_id]; validate_job('train', job)
            P, _ = checked('preflight', job, 'cold-state')
            initial = load(P/'native/initial-state.json')
            require(initial['identity']['sha256'] == gate['preflights'][case_id]['model_revision'],
                    'inhibition_cold_initial_model_differs_from_gate')
            write(W/'condition.json', condition_record(job, initial, runtime,
                dict(native_memory_bytes=q['native_memory_bytes'], native_wall_seconds=q['native_wall_seconds'],
                     controller_memory_bytes=q['controller_memory_bytes'], maximum_primary_bytes=q['maximum_primary_bytes'])))
            path = W/'train-job.json'; write(path, job); progress('train-'+case_id)
            P = W/'train'; P.mkdir(); groups.append(P/'process/contained')
            with applied_loader_environment(runtime):
                native = execute(runtime, ['--app-ini', runtime['app_ini']['path'], '--timelearner-train', str(path),
                    '--timelearner-output', str(P/'native')], Path(runtime['executable']['path']).parent,
                    P/'process', q['native_wall_seconds'], memory_bytes=q['native_memory_bytes'], tasks=64,
                    cooperative_capture=True, cancel_file=C/'cancel.request', monitor=guard)
            write(P/'process-result.json', native)
            require(native['all_processes_closed'] and native.get('runtime_provenance') == 'loaded_files_captured',
                    'inhibition_train_group_closure_or_capture')
            snapshots = []
            for path in sorted((P/'native').glob('train_physical_model_data*.json')):
                snapshots.append(dict(file=file_record(path), audit=audit_physical_model_data(load(path))))
                gc.collect()
            require(snapshots, 'inhibition_train_physical_DATA_missing')
            write(W/'physical-snapshots.json', dict(snapshots=snapshots, Native_execution=native['execution'],
                full_history_audit_complete=False, recognition_complete=False, scientific_verdict=None))
            result = dict(case_id=case_id, Native_execution=native['execution'], physical_snapshots=len(snapshots),
                          physical_snapshot_audit=file_record(W/'physical-snapshots.json'), native_calls=2)
        guard()
        require(_source_snapshot(A, q['actor_commit']) == before and source_closure(sdk) == closure,
                'inhibition_sources_or_SDK_changed')
        write(O/'terminal.json', dict(execution='completed', validity='valid', operation=q['operation'],
              primary_output=str(W), result=result, all_Native_groups_closed=True,
              full_history_audit_complete=False, recognition_complete=False, primary_publication_complete=False,
              scientific_verdict=None))
    except BaseException as error:
        write(O/'failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True))
        raise
    finally:
        if all(not(p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in groups):
            if dl is not None:
                disk.release(dl['token'], note='Finite inhibition job and all owned Native groups closed; files retained')
            if lease is not None:
                main.release(lease['token'], note='Finite inhibition job and all owned Native groups closed; no recognition claim')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('request', type=Path)
    run(parser.parse_args().request)
