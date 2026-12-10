"""One declared F/480ms/2048 resource pilot or its conditional cold control.

There is no automatic retry, frequency promotion, calibration or Test here.
Train and the 60 post-restoration windows share the original 24-hour limit.
Closed source data are published and restored before this attempt is complete.
"""
import argparse
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

BASE = Path('/home/user/dendr-timelearner2')
HOST = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def tree_bytes(root):
    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and not p.is_symlink())


def run(controls, *, preflight=False):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    assert q['schema_version'] in (1, 2, 3, 4)
    m40=q['schema_version']==4
    cold_control = q['schema_version'] in (2,4)
    jump12=q['schema_version']==3
    BASE=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    HOST=Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/timelearner-refactor')
    local_restore=jump12 or m40
    local_floor=64 if m40 else (32 if jump12 else 16)
    primary_reserve=1 if m40 else (9 if jump12 else 112)
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    if m40:assert q['worker_host']=='M40' and q['verified_restoration_location']=='executor_local'
    if jump12:assert q['worker_host']=='Jump12' and q['verified_restoration_location']=='executor_local'
    assert q['kind'] == ('dendr_timelearner2_frequency_control' if cold_control else 'dendr_timelearner2_resource_pilot')
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    unit = q['unit']+('-preflight' if preflight else '')
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+unit+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = BASE/'sdk'/('historical-python-support-20261207-a1' if local_restore else 'elder-console-20261207-a1')
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    import Scripts.StructTrain.TimeLearner as package_namespace
    for name in ('contained_process', 'contained_runner'):
        path = controls/(name+'.py')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == q['files'][path.name]
        full = 'Scripts.StructTrain.TimeLearner.'+name
        spec = importlib.util.spec_from_file_location(full, path); module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module; spec.loader.exec_module(module); setattr(package_namespace, name, module)
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, applied_loader_environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect, resource_usage
    from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution, _artifact_records
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.dendr_configuration import native_job
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.composite_certificate_evidence import accepted_measurement_records
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    runtime_path = BASE/'readbacks'/('m40-console-reuse-20261210-a1' if m40 else
        ('jump12-console-reuse-20261207-a1' if jump12 else 'elder-console-20261207-a1'))/'NeuroModelerConsole-runtime.json'
    runtime = load(runtime_path); before = source_closure(sdk)
    require(before == runtime['source_closure'], 'pilot_sdk_runtime_mismatch'); verify_runtime(runtime)
    if local_restore:
        admission=load(resolve(q['runtime_admission'],context))
        require(admission['kind']=='dendr_timelearner2_relocated_runtime_admission' and admission['validity']=='valid' and
            admission['runtime_fingerprint']==runtime['runtime_fingerprint'] and admission['actual_native_model_ticks']==0 and
            admission['actual_loaded_files_and_whole_group_checked'],'pilot_relocated_runtime_not_admitted')
    for name, binding in q['files'].items():
        require('/' not in name and file_record(controls/name)['sha256'] == binding, 'pilot_input_changed:'+name)
    condition, corpus, kernel, archive, job = [load(controls/name) for name in
        ('condition.json', 'corpus.json', 'kernel.json', 'receiver-archive.json', 'job.json')]
    require(condition['variant'] == 'F' and condition['nominal_span_ms'] == 480 and
        condition['training']['physical_packet_limit'] == 2048 and condition['initial_state']['kind'] == 'canonical' and
        q['condition_id'] == condition['id'] and job == native_job(condition, corpus, kernel, archive, q['job_id']) and
        job['configuration']['model']['frequency_hz'] == (20000 if cold_control or condition['receiver_capacity_f'] != 1e-9 else 2000),
        'pilot_not_declared_condition_or_primary_frequency')
    if cold_control:
        require(condition['receiver_capacity_f'] == 1e-9 and corpus['frequency_hz'] == 20000 and
            q['resource_pilot'] is False and q['technical_repeat'] is False,
            'frequency_control_not_a_primary_pilot_or_retry')
        previous = load(resolve(q['primary_result'], context))
        closed = load(resolve(q['primary_terminal'], context))
        require(closed['kind'] == 'dendr_timelearner2_resource_pilot_result' and closed['execution'] == 'completed' and
            closed['validity'] == 'valid' and closed['condition_id'] == condition['id'] and closed['frequency_hz'] == 2000 and
            previous['condition_id'] == condition['id'] and previous['frequency_hz'] == 2000 and
            previous['full_source_join_verified'] and previous['scientific_trains'] == 1 and
            previous['study_converged'] is False and previous['frequency_control_20000_eligible'] is True and
            previous['frequency_decision_before_cal_or_test'] is True and previous['calibration_or_test_executed'] is False,
            'frequency_control_requires_valid_pre_test_algorithm_stop')
        index_ref = closed['publication']['references']['bundle/bundle.json']
        index = load(resolve(index_ref, context))
        require(index['members']['controller/result.json'] ==
            dict(bytes=q['primary_result']['bytes'], sha256=q['primary_result']['sha256']) and
            index['members']['controller/cases/train/native/job.json'] ==
            dict(bytes=q['primary_job']['bytes'], sha256=q['primary_job']['sha256']) and
            closed['publication']['packing']['verification']['all_original_bytes_verified'] and
            closed['publication']['restoration']['source_archive_modified'] is False,
            'frequency_control_primary_source_binding')
        original_job = load(resolve(q['primary_job'], context))
        original_corpus = load(controls/'original-corpus.json')
        require(original_corpus['frequency_hz'] == 2000 and
            original_job == native_job(condition, original_corpus, kernel, archive, original_job['configuration']['run_id']) and
            corpus['patterns'][0]['isi_s'] == original_corpus['patterns'][0]['isi_s'] and
            job['configuration']['search'] == original_job['configuration']['search'],
            'frequency_control_changed_physics_inputs_or_search_budget')
    gates = {name:load(resolve(ref, context)) for name,ref in q['admissions'].items()}
    require(gates['source']['source_generator_admitted'] and gates['source']['all_actual_traces_independently_read'] and
        gates['source']['scientific_source_windows'] == 5600 and gates['source']['source_conditions'] == 20,
        'pilot_source_not_admitted')
    require(gates['numerics']['validity'] == 'valid' and len(gates['numerics']['cases']) == 16 and
        all(r['validity'] == 'valid' for r in gates['numerics']['cases']) and
        gates['resolution']['all_declared_profiles_admitted'], 'pilot_frequency_gate_missing')
    require(gates['resources']['validity'] == 'valid' and gates['resources']['full_runner_and_loaded_files_checked'] and
        gates['resources']['source_unchanged'] and gates['resources']['recorded_kernel_peak_bytes'] >=
        gates['resources']['maximum_fixture_allocation_bytes'] and gates['reservations']['validity'] == 'valid' and
        gates['reservations']['tests'] == 7 and gates['reservations']['failures'] == gates['reservations']['errors'] ==
        gates['reservations']['skipped'] == 0, 'pilot_resource_protocol_gate_missing')
    prefix = condition['id'].rsplit('_b2048_f', 1)[0]+'_b128_b-f'+str(corpus['frequency_hz'])
    numerical = next(r for r in gates['numerics']['cases'] if r['id'] == prefix)
    require(numerical['numerical_status'] == 'admissible' and numerical['model_revision'] == q['initial_model_revision'],
        'pilot_initial_graph_not_numerically_admitted')
    require(shutil.disk_usage(BASE).free >= (96+local_floor if local_restore else 96)*GIB and
            shutil.disk_usage(PRIMARY).free >= (64+primary_reserve)*GIB,
            'pilot_full_export_and_restore_reserve_unavailable')
    if m40:
        available=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
            if line.startswith('MemAvailable:')))*1024
        require(available>=25*GIB,'pilot_M40_actual_memory_floor')
    modules = {}
    for name in ('dendr_postrestore', 'dendr_closed_publication'):
        full = 'Scripts.StructTrain.TimeLearner.'+name
        spec = importlib.util.spec_from_file_location(full, controls/(name+'.py'))
        module = importlib.util.module_from_spec(spec); sys.modules[full] = module; spec.loader.exec_module(module)
        modules[name] = module
    reader = modules['dendr_postrestore']
    if preflight:
        target = BASE/'readbacks'/(q['job_id']+'-preflight'); require(not target.exists(), 'pilot_preflight_new_output')
        target.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3')
        token = registry.reserve('dtl2-'+q['job_id']+'-preflight', [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (runtime_path.parent, 'read'), (target, 'write'))],
            ttl_seconds=600, demands=dict(slots=1, memory_bytes=GIB, disk_bytes=64*1024**2))
        try:
            write(target/'reservation.json', token)
            write(target/'terminal.json', dict(kind='dendr_timelearner2_resource_pilot_preflight', schema_version=1,
                execution='completed', validity='valid', condition_id=condition['id'], native_calls=0,
                scientific_trains=0, job_sha256=job['sha256'], initial_model_revision=q['initial_model_revision'],
                runtime_fingerprint=runtime['runtime_fingerprint'], source_closure=before,
                native_training_admitted=False, reason='operational input preflight only; pilot still required'))
        finally:registry.release(token['token'], note='Pilot input preflight closed without Native calls')
        return
    output = BASE/'readbacks'/q['job_id']; require(not output.exists(), 'pilot_new_attempt_required'); output.mkdir()
    source_output = output/'source'; source_output.mkdir(); cases = source_output/'cases'; cases.mkdir()
    case = cases/'train'; case.mkdir(); verification = cases/'postrestore'; verification.mkdir()
    host = Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3')
    lease = disk = None; native_directories = []; last = [0.]; deadline = None
    resource_records = []; working_peak = [0]
    def monitor(state=None):
        if time.monotonic()-last[0] < 2:return
        working_peak[0] = max(working_peak[0], tree_bytes(output))
        require(tree_bytes(source_output) <= 32*GIB, 'pilot_primary_resource_ceiling')
        require(shutil.disk_usage(BASE).free >= local_floor*GIB and shutil.disk_usage(PRIMARY).free >= 64*GIB,
                'pilot_disk_floor')
        if lease:host.heartbeat(lease['token'], ttl_seconds=112000)
        if disk:volume.heartbeat(disk['token'], ttl_seconds=112000)
        last[0] = time.monotonic()
    def native(args, directory, seconds):
        require(seconds >= 1, 'pilot_train_wall_budget_exhausted_before_next_phase')
        native_directories.append(directory)
        with applied_loader_environment(runtime):
            result = execute(runtime, ['--app-ini', runtime['app_ini']['path'], *args,
                '--timelearner-output', str(directory/'native')], Path(runtime['executable']['path']).parent,
                directory/'process', maximum_wall_seconds=seconds, memory_bytes=16*GIB,
                tasks=256, cooperative_capture=True, monitor=monitor, resource_usage=True)
        require(result['execution'] == 'completed' and result['runtime_provenance'] == 'loaded_files_captured' and
            result['ownership_scope'] == 'bound_cgroup' and result['all_processes_closed'] and
            permits_positive_audit(directory/'process', result.get('operational_diagnostics')), 'pilot_native_technical_failure')
        usage = resource_usage(directory/'process/contained')
        resource_records.append(dict(phase=directory.name, wall_seconds=result['wall_seconds'], usage=usage))
        write(directory/'resources.json', usage)
        return result
    try:
        lease = host.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (runtime_path.parent, 'read'), (output, 'write'))],
            ttl_seconds=112000, demands=dict(slots=1, memory_bytes=24*GIB, disk_bytes=(96 if local_restore else 80)*GIB))
        published = PRIMARY/'runs'/q['job_id']
        materialized = output/'primary-verified-cache' if local_restore else PRIMARY/'historical-input-cache'/q['job_id']
        package_copy = materialized.with_name(materialized.name+'-package')
        volume_paths=(PRIMARY/'objects',published) if local_restore else (PRIMARY/'objects',published,materialized,package_copy)
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access='write') for p in volume_paths],
            ttl_seconds=112000, demands=dict(disk_bytes=primary_reserve*GIB))
        write(source_output/'reservations.json', dict(worker=lease, primary=disk))
        write(source_output/'declaration.json', q)
        write(case/'cli.json', inspect_native_cli(runtime, ['train', 'probe']))
        intents = PRIMARY/'runs/study-control/scientific-intents'; intents.mkdir(exist_ok=True)
        write(intents/(condition['id']+'-f'+str(corpus['frequency_hz'])+'.json'),
            dict(condition_id=condition['id'], frequency_hz=corpus['frequency_hz'], job_id=q['job_id'],
                job_sha256=job['sha256'], native_train_launch_reserved=True, actual_started_not_yet_attested=True,
                technical_retry=False, resource_pilot=not cold_control, maximum_physical_windows=2048,
                runtime_fingerprint=runtime['runtime_fingerprint'], conditional_frequency_control=cold_control,
                primary_result=q.get('primary_result')))
        deadline = time.monotonic()+86400
        native(['--timelearner-train', str(controls/'job.json')], case, deadline-time.monotonic())
        execution = load(case/'native/execution.json')
        require(execution['sha256'] == digest({k:v for k,v in execution.items() if k != 'sha256'}) and
            execution['execution'] == 'completed' and execution['job_sha256'] == job['sha256'], 'pilot_train_execution_changed')
        _artifact_records(case/'native', execution)
        require(load(case/'native/initial-state.json')['identity']['sha256'] == q['initial_model_revision'],
                'pilot_actual_initial_graph_changed')
        count = execution['native_execution_counts']['native_trials']
        require(type(count) is int and count <= 1988, 'pilot_search_consumed_final_reserve')
        actual_epoch = execution['terminal_boundary']['actual_model_epoch']
        snapshots = []
        for path in sorted((case/'native').glob('train_physical_model_data*.json')):
            data = load(path)
            if data['model_revision'] == execution['model_revision'] and data['capture_record']['model_epoch'] == actual_epoch:
                audit_physical_model_data(data); snapshots.append((path, data))
        require(bool(snapshots) and all(row[1] == snapshots[0][1] for row in snapshots), 'pilot_actual_terminal_snapshot_missing')
        snapshot_path, physical = snapshots[0]; final = None; post_status = 'original_references_incomplete'
        if physical['capture_record']['reference_complete']:
            post = reader.make_job(physical, q['job_id']+'/postrestore', passes=2)
            post_path = verification/'job.json'; write(post_path, post)
            native(['--timelearner-probe', str(post_path)], verification, min(21600, deadline-time.monotonic()))
            final = reader.audit(verification/'native', post)
            require(final['physical_windows'] == 60 and count+60 <= 2048, 'pilot_physical_total_exceeded')
            write(verification/'independent-postrestore.json', final); post_status = 'completed'
        # All Native cgroups are closed before allowing the Python DATA reader
        # to use the whole existing 24GiB lease. It never overlaps a 16GiB Native.
        require(all(inspect(p/'process/contained')['all_processes_closed'] for p in native_directories), 'pilot_native_still_live_before_audit')
        subprocess.run(['systemctl', '--user', 'set-property', '--runtime', q['unit']+'.service', 'MemoryMax=24G'], check=True)
        audit = audit_execution('train', case/'native', job); write(case/'independent-training.json', audit)
        package = load(case/'native'/execution['package_path']); history = package['historical_state']
        require(physical['neuron']['graph']['identity'] == package['neuron']['graph']['identity'] and
            physical['parameters'] == package['trained_inputs'] and physical['protocol'] == package['protocol'] and
            physical['configuration'] == package['configuration'] and
            physical['capture_record']['capture_revision'] == history['capture_revision'] and
            physical['capture_record']['capture_epoch'] == history['capture_epoch'], 'pilot_physical_snapshot_source_join_failed')
        references,_ = accepted_measurement_records(history['measurement_archive'])
        require(physical['neuron']['metadata']['training']['captured_per_input'] ==
            ([r['measurement']['raw_potential'] for r in references] if history['reference_complete'] else []),
            'pilot_initial_reference_amplitudes_changed')
        if history['reference_complete']:
            require([r['measurement_group_id'] for r in physical['capture_record']['references']] ==
                [r['group_id'] for r in references], 'pilot_original_reference_groups_changed')
        converged = final is not None and final['criteria']['F']['fresh_two_pass_convergence']
        write(source_output/'result.json', dict(kind='dendr_timelearner2_resource_pilot_measurements', schema_version=1,
            condition_id=condition['id'], frequency_hz=corpus['frequency_hz'], native_training_outcome=execution['training_outcome'],
            actual_model_revision=execution['model_revision'], native_training_windows=count,
            initial_model_revision=q['initial_model_revision'],native_stop_reason=package['reason'],
            actual_graph_equals_declared_initial=execution['model_revision']==q['initial_model_revision'],
            final_windows=60 if final is not None else 0, physical_windows=count+(60 if final is not None else 0),
            postrestore_status=post_status, study_converged=converged,
            original_criterion_satisfied_after_restoration=converged,
            conditional_frequency_control=cold_control, primary_result=q.get('primary_result'),
            baseline_native_certificate_present=package['certificate'] is not None,
            frequency_control_20000_eligible=corpus['frequency_hz'] == 2000 and not converged,
            frequency_decision_before_cal_or_test=True, calibration_or_test_executed=False,
            source_snapshot=file_record(snapshot_path), full_source_join_verified=True,
            native_execution_attested_separately=True, technical_retry=False, scientific_trains=1,
            native_resources=resource_records))
        del package, history, references, snapshots, physical; gc.collect()
        require(source_closure(sdk) == before, 'pilot_sdk_changed'); verify_runtime(runtime); monitor()
        write(source_output/'native-closures.json', dict(all_processes_closed=True, cases=[dict(output=str(p),
            state=inspect(p/'process/contained')) for p in native_directories]))
        primary_bytes = tree_bytes(source_output); require(primary_bytes <= 32*GIB, 'pilot_primary_resource_ceiling')
        publication = modules['dendr_closed_publication'].publish_closed_tree({'controller':source_output}, output/'package',
            published, materialized, context, maximum_files=30000, maximum_bytes=32*GIB,
            **(dict(maximum_archive_bytes=primary_reserve*GIB-16*1024**2) if local_restore else {}))
        group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].lstrip('/')
        controller_resources = {name:(group/name).read_text() if (group/name).exists() else None
            for name in ('memory.peak', 'cpu.stat', 'io.stat')}
        require(controller_resources['memory.peak'] is not None, 'pilot_controller_peak_missing')
        write(output/'terminal.json', dict(kind=('dendr_timelearner2_frequency_control_result' if cold_control else
            'dendr_timelearner2_resource_pilot_result'), schema_version=1,
            execution='completed', validity='valid', condition_id=condition['id'], frequency_hz=corpus['frequency_hz'],
            primary_bytes=primary_bytes, working_disk_peak_observed_bytes=max(working_peak[0], tree_bytes(output)),
            native_resources=resource_records, controller_resources=controller_resources,
            scientific_trains=1, study_converged=converged, publication=publication,
            replica_publication='pending', resource_admission_for_mass_series=False,
            verified_restoration_location='executor_local' if local_restore else 'primary_cache',
            scientific_verdict=None))
        for logical,path in [('terminal.json',output/'terminal.json'),('scientific-result.json',source_output/'result.json'),
            ('training-job.json',case/'native/job.json'),('physical-model.json',snapshot_path)]:
            write_json_record(published/(logical+'.archive.json'),store(path,context),output_root=published)
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(),
            automatic_retry=False, automatic_frequency_promotion=False, scientific_verdict=None)); raise
    finally:
        rows = [dict(output=str(p), state=inspect(p/'process/contained')) for p in native_directories
                if (p/'process/contained/request.json').exists()]
        closed = all(row['state']['all_processes_closed'] for row in rows)
        write(output/'native-closures.json', dict(all_processes_closed=closed, cases=rows))
        if closed:
            if disk:volume.release(disk['token'], note='Single resource pilot and publication writers closed')
            if lease:host.release(lease['token'], note='Single resource pilot and publication writers closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    parser.add_argument('--preflight', action='store_true'); args = parser.parse_args()
    run(args.controls, preflight=args.preflight)
