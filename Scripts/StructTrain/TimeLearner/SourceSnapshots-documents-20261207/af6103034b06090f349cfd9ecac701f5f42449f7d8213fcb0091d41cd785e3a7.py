"""One declared cold profile condition, using the production native pipeline.

This worker does not change the learning algorithm or infer convergence from a
closed process. Physical DATA is retained before the separate full-history
reader, actual model handoff, calibration and frozen evaluation.
"""
from copy import deepcopy
from pathlib import Path
import gc
import json
import os
import re
import shutil
import sys
import time
import traceback

from .native_evidence import load, require
from .runtime import applied_loader_environment, file_record, source_closure


def closed_physical_snapshots(native_directory, *, maximum_attempts=5, retry_seconds=1.):
    """Re-read closed new output without weakening strict provenance capture.

    SMB may expose delayed metadata immediately after the native writer exits.
    Two complete strict reads must match. A changed successful record or invalid
    model is terminal; neither the model nor Train is ever restarted here.
    """
    from .physical_model_data_evidence import audit_physical_model_data
    files = sorted(Path(native_directory).glob('train_physical_model_data*.json'))
    previous = None; attempts = []
    for attempt in range(maximum_attempts):
        try:
            records = [dict(file=file_record(f), audit=audit_physical_model_data(load(f))) for f in files]
        except RuntimeError as error:
            if not str(error).startswith('file changed during provenance capture: '):
                raise
            attempts.append(dict(attempt=attempt+1, strict_capture_error=repr(error)))
        else:
            attempts.append(dict(attempt=attempt+1, strict_capture_complete=True))
            if previous is not None:
                require(records == previous, 'profile_cold_closed_snapshot_bytes_or_model_changed')
                return records, attempts
            previous = records
        if attempt+1 < maximum_attempts:
            time.sleep(retry_seconds)
    raise RuntimeError('profile_cold_closed_snapshot_stability_unresolved:' + json.dumps(attempts))


def audit_profile_graph(initial, archive):
    """Check effective child physics against the imported immutable image."""
    from .model_identity import canonical_model_sha256 as digest
    identity = initial['identity']
    require(identity['valid'] and digest(identity['model']) == identity['sha256'],
            'profile_cold_initial_identity')
    expected = {n['path']: n for n in archive['graph']['identity']['model']['nodes']}
    actual = {n['path']: n for n in identity['model']['nodes']}
    require(actual['$']['class'] == archive['graph']['component_class'] and
            all(n['frequency_hz'] == '2000' for n in actual.values()) and
            ('$.LTMembrane' in actual) == ('$.LTMembrane' in expected),
            'profile_cold_effective_class_frequency_or_LT')
    checked = []; synapses = []; membranes = []
    for path, node in actual.items():
        role = path.rsplit('.', 1)[-1]
        lt = path.startswith('$.LTMembrane.')
        match = re.fullmatch(r'(Exc|Inh)Synapse[1-9][0-9]*', role)
        if match:
            template = expected[('$.LTMembrane.' if lt else '$.Soma1.') + match[1] + 'Synapse1']
            keys = ('DissociationTC', 'SecretionTC', 'TypicalPulseDuration',
                    'UsePulseSignal', 'UsePresynapticInhibition', 'InhibitionCoeff')
            require(node['class'] == template['class'] and all(
                    node['parameters'][k] == template['parameters'][k] for k in keys),
                    'profile_cold_effective_synapse_changed:' + path)
            synapses.append(path)
        if re.fullmatch(r'\$\.(Soma[1-9][0-9]*|Dendrite[1-9][0-9]*_[1-9][0-9]*|LTMembrane)', path):
            template = expected['$.LTMembrane' if path == '$.LTMembrane' else '$.Soma1']
            require(node['class'] == template['class'] and all(
                    node['parameters'][k] == template['parameters'][k]
                    for k in ('FeedbackGain', 'UseAveragePotential')),
                    'profile_cold_effective_membrane_changed:' + path)
            membranes.append(path)
        if role not in ('ExcChannel', 'InhChannel'):
            continue
        template = expected[('$.LTMembrane.' if lt else '$.Soma1.') + role]
        keys = ('Capacity', 'Resistance', 'RestingResistance', 'FBResistance',
                'UseAveragePotential', 'UseAverageSynapsis', 'Type')
        require(node['class'] == template['class'] and all(
                node['parameters'][k] == template['parameters'][k] for k in keys),
                'profile_cold_effective_channel_changed:' + path)
        checked.append(path)
    require(checked and all(path + '.' + role in checked for path in actual
            if path.startswith(('$.Soma', '$.Dendrite', '$.LTMembrane')) and
            '.' not in path[2:] for role in ('ExcChannel', 'InhChannel')),
            'profile_cold_membrane_channel_inventory')
    return dict(model_revision=identity['sha256'], channels_checked=checked,
                synapses_checked=synapses, membranes_checked=membranes,
                additional_LT_membrane='$.LTMembrane' in actual)


def condition_record(job, initial, runtime, request):
    from .condition import CONDITION_ROLES, ConditionSpec, artifact
    c = deepcopy(job['configuration']); c.pop('run_id')
    payloads = dict(
        algorithm=dict(id='native-finite-profile-cold-v1',
            native_code={k: v['head'] for k, v in runtime['source_closure'].items()},
            executable_sha256=runtime['executable']['sha256']),
        model_spec=c['model'], storage_profiles=dict(profiles=job['profile_archives']),
        initial_state=dict(cold=True, model_revision=initial['identity']['sha256']),
        training_plan=dict(configuration=c, optional_modes=job['optional_modes']),
        input_data=dict(target_isi=c['model']['initial_isi'], sample_id=c['sample_id']),
        presentation_protocol={k: c[k] for k in ('duration', 'windows', 'peak_selection', 'stimulus_profile')},
        calibration_spec=dict(performed=False), evaluation_spec=dict(performed=False),
        execution_policy={k: request[k] for k in
            ('native_memory_bytes', 'native_wall_seconds', 'maximum_primary_bytes')},
        randomness_spec=dict(declared_random_factors=[], cold_runs_per_condition=1))
    if request.get('resource_source_binding') is not None:
        payloads['algorithm']['runtime_resource_source'] = request['resource_source_binding']['identity']['sha256']
    records = {role: artifact(role, payloads[role]) for role in CONDITION_ROLES}
    condition = ConditionSpec(controller_version=2, amplitude_goal='captured_per_input',
                             **{k: v['sha256'] for k, v in records.items()})
    condition.resolve({v['sha256']: v for v in records.values()})
    return dict(condition=condition.to_object(), artifacts=records)


def run(request):
    from .contained_process import inspect
    from .contained_runner import execute
    from .external_archive import _data_root
    from .generated_metadata import write_json_record
    from .model_identity import canonical_model_sha256 as digest
    from .native_characterization import prepare_job
    from .native_pipeline_worker import audit_execution, run_job, validate_job
    from .owned_python_job import _allocated_output_bytes, _source_snapshot
    from .physical_model_data_evidence import audit_physical_model_data
    from .prepared_count_training import factor_control_job
    from .process_runner import verify_runtime
    from .resource_reservations import Reservations, coalesce_resource_requests

    request = Path(request).resolve(strict=True); C = request.parent; q = load(request)
    B, A, S, D, W = map(Path, (q[k] for k in ('base', 'actor', 'sdk_source', 'data', 'primary_output')))
    O = B/'readbacks'/q['job_id']
    require(sys.platform == 'linux' and q['kind'] == 'timelearner_finite_profile_cold_job' and
            q['schema_version'] == 1 and C == B/'requests'/q['job_id'] and not O.exists() and
            not W.exists() and W.parent == D/'experiments/timelearner' and
            file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
            file_record(Path(__file__).resolve()) == q['controller_record'] and
            file_record(C/'job.json') == q['job_record'], 'profile_cold_request_or_files')
    _data_root(D)
    job = load(C/'job.json'); validate_job('train', job)
    require(len(job['profile_archives']) == 1 and len(job['configuration']['model']['inputs']) == 4 and
            job['configuration']['model']['frequency_hz'] == 2000 and
            job['optional_modes']['sync_capacitance_trim'] == 0, 'profile_cold_declared_scope')
    runtime_path = Path(q['runtime']['path']); runtime = load(runtime_path)
    require(file_record(runtime_path) == q['runtime'], 'profile_cold_runtime_record')
    verify_runtime(runtime); closure = source_closure(S)
    require(closure == runtime['source_closure'], 'profile_cold_runtime_sources')
    binding = q.get('resource_source_binding')
    resource_check = None
    if binding is not None:
        import importlib.util
        helper = C/'runtime-resources.py'
        require(file_record(helper) == binding['helper'] and
                runtime.get('deployment', {}).get('actual_resource_root') == binding['root'] and
                runtime['deployment']['archived_resource_source'] == binding['identity'],
                'profile_cold_runtime_resource_declaration')
        spec = importlib.util.spec_from_file_location(
            'Scripts.StructTrain.TimeLearner.native_runtime_archive', helper)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        def resource_check():
            require(module.resource_source(binding['root']) == binding['identity'],
                    'profile_cold_runtime_resources_changed')
        resource_check()
    else:
        require(runtime.get('deployment', {}).get('archived_resource_source') is None,
                'profile_cold_bound_deployment_requires_resource_binding')
    before = _source_snapshot(A, q['actor_commit'])
    cgroup = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
    require((cgroup/'memory.max').read_text().strip() == str(q['controller_memory_bytes']) and
            (cgroup/'memory.swap.max').read_text().strip() == '0', 'profile_cold_controller_limits')
    available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:')))*1024
    require(available >= q['controller_memory_bytes']+q['native_memory_bytes']+2*1024**3,
            'profile_cold_host_memory')
    require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] + 32*1024**2 and
            shutil.disk_usage(D).free >= 32*1024**3 + q['maximum_primary_bytes'],
            'profile_cold_disk_admission')
    O.mkdir(); W.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1); sys.stdout = sys.stderr = log
    main = Reservations.open_existing(B/'resource-reservations.sqlite3')
    disk = Reservations.open_existing(q['primary_registry']); lease = volume = None
    groups = []; started = time.monotonic(); last = [0.]
    def write(p, value):
        return write_json_record(p, value, output_root=W if p.is_relative_to(W) else O)
    def guard(_=None):
        if time.monotonic()-last[0] < 2: return
        last[0] = time.monotonic()
        require(not(C/'cancel.request').exists() and time.monotonic()-started < q['maximum_wall_seconds'] and
                shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] and
                shutil.disk_usage(D).free >= 32*1024**3 and
                _allocated_output_bytes(O) <= 32*1024**2 and
                _allocated_output_bytes(W) <= q['maximum_primary_bytes'], 'profile_cold_bound')
        main.heartbeat(lease['token'], ttl_seconds=1200)
        disk.heartbeat(volume['token'], ttl_seconds=1200)
    def checked(mode, native_job, name):
        guard(); p = W/(name+'-job.json'); write(p, native_job); out = W/name
        groups.append(out/'process/contained')
        result = run_job(mode, p, None, runtime_path, out, 900,
            process_policy=dict(kind='timelearner_native_process_policy', schema_version=1,
                backend='bound_cgroup', memory_bytes=q['native_memory_bytes'], tasks=64,
                cooperative_capture=True), monitor=guard)
        require(result['execution'] == 'completed' and result['validity'] == 'valid' and
                inspect(groups[-1])['all_processes_closed'], 'profile_cold_gate:' + name)
        return out
    try:
        resources = [
            dict(path=str(p), access=a) for p, a in
            ((A,'read'), (C,'read'), (S,'read'), (Path(runtime['executable']['path']).parent,'read'), (O,'write'))]
        if binding is not None:
            resources.append(dict(path=binding['root'], access='read'))
        lease = main.reserve(q['job_id'], coalesce_resource_requests(resources),
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=q['controller_memory_bytes']+
                q['native_memory_bytes'], disk_bytes=32*1024**2))
        volume = disk.reserve(q['job_id'], [dict(path=str(W), access='write')], ttl_seconds=1200,
                              demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write(O/'reservations.json', dict(main=lease, primary=volume))
        write(O/'owner.json', dict(pid=os.getpid(), unit=q['unit'],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]))
        p = checked('preflight', job, 'cold-state'); initial = load(p/'native/initial-state.json')
        require(initial['training_started'] is False and initial['dynamics_checkpoint'] is False and
                initial['configuration_sha256'] == digest(job['configuration']) and
                len(initial['parameters']) == 4 and all(v['length'] == 1 and v['synapses'] == 1 and
                    v['resistance'] == 86e6 for v in initial['parameters']), 'profile_cold_not_declared_cold')
        physics = audit_profile_graph(initial, job['profile_archives'][0]); controls = None
        if job['configuration']['model']['normalization'] == 'N0':
            p = checked('preflight', factor_control_job(job), 'positive-control-Ns2')
            control = load(p/'native/initial-state.json'); audit_profile_graph(control, job['profile_archives'][0])
            require(control['parameters'][0]['synapses'] == 2 and
                    len(control['identity']['model']['nodes']) > len(initial['identity']['model']['nodes']),
                    'profile_cold_Ns_factor_not_effective')
            controls = file_record(p/'native/initial-state.json')
        write(W/'cold-start-accepted.json', dict(physics=physics, Ns2_control=controls,
            amplitude_references_imported=False, condition=condition_record(job, initial, runtime, q)))
        if binding is not None:
            write(W/'runtime-resource-source.json', dict(root=binding['root'],
                identity=binding['identity'], strictly_checked_before_Native=True))
        for i in range(4):
            probe = prepare_job(job, i, q['job_id']+'/readiness/'+str(i), maximum_wall_seconds=180)
            p = checked('probe', probe, 'reference-readiness-'+str(i))
            audit = audit_execution('probe', p/'native', probe)
            write(p/'readiness-audit.json', audit)
            if not(audit['observation_complete'] and audit['observation_valid']):
                if resource_check is not None:
                    resource_check()
                write(O/'terminal.json', dict(execution='completed', validity='reference_unresolved',
                    new_Train=0, input_index=i, observation=file_record(p/'readiness-audit.json'),
                    scientific_verdict=None))
                return
        del initial; gc.collect(); path = W/'train-job.json'; write(path, job)
        p = W/'train'; groups.append(p/'process/contained')
        write(O/'progress.json', dict(phase='cold-native-Train', condition_id=q['condition_id']))
        with applied_loader_environment(runtime):
            result = execute(runtime, ['--app-ini', runtime['app_ini']['path'], '--timelearner-train', str(path),
                '--timelearner-output', str(p/'native')], Path(runtime['executable']['path']).parent,
                p/'process', q['native_wall_seconds'], memory_bytes=q['native_memory_bytes'], tasks=64,
                cooperative_capture=True, cancel_file=C/'cancel.request', monitor=guard)
        write(W/'process-result.json', result)
        require(result['all_processes_closed'], 'profile_cold_native_group_live')
        snapshots, snapshot_reads = closed_physical_snapshots(p/'native')
        write(W/'physical-snapshots.json', dict(snapshots=snapshots, source_execution=result['execution'],
            closed_snapshot_strict_reads=snapshot_reads,
            full_history_audit_complete=False, recognition_complete=False, scientific_verdict=None))
        require(_source_snapshot(A, q['actor_commit']) == before and source_closure(S) == closure and
                file_record(runtime_path) == q['runtime'] and
                file_record(Path(__file__).resolve()) == q['controller_record'] and
                file_record(C/'job.json') == q['job_record'], 'profile_cold_immutable_sources_changed')
        if resource_check is not None:
            resource_check()
        write(O/'terminal.json', dict(execution='completed', Native_execution=result['execution'],
            runtime_provenance=result.get('runtime_provenance'), new_Train=1, condition_id=q['condition_id'],
            physical_snapshots=len(snapshots), all_Native_groups_closed=True,
            separate_runtime_resources_verified=binding is not None,
            full_history_audit_complete=False, recognition_complete=False, scientific_verdict=None))
    except BaseException as error:
        write(O/'failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
                                    no_automatic_Native_retry=True)); raise
    finally:
        if all(not(p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in groups):
            if volume: disk.release(volume['token'], note='All owned native groups closed; primary retained.')
            if lease: main.release(lease['token'], note='All owned groups closed; no implicit training verdict.')
