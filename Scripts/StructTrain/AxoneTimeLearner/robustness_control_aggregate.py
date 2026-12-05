"""Independent readback of the whole real P7 1+10 control; never run a model."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
from main_capacity import DiskCapacity, record
from framed_artifacts import FramedArtifactReader
from robustness_batch_reader import records as artifact_records

KIND = 'axone_robustness_window_control_analysis'


def execution_report(value):
    c.need(value.get('kind') == 'axone_robustness_control_execution' and value.get('analysis_complete') is True and
        value.get('native_controls_complete') is True and type(value.get('cases_complete')) is int and value['cases_complete'] == 11 and
        value.get('independent_group_audit_complete') is False and value.get('scientific_group_execution_accepted') is False and
        value.get('controller_stop_reason') is None and set(value.get('cases',{})) == set(c.CASES), 'aggregate_real_complete_execution')
    return value


def owned(folder, entry, memory, processes, wall, original_folder=None):
    h = c.b.h
    result, owner, request = [h.read(folder/name) for name in ('result.json', 'owned-process.json', 'request.json')]
    c.need(result.get('kind') == 'axone_windows_owned_worker_result' and result.get('schema_version') == 1 and
        result.get('ownership_scope') == 'bound_windows_worker_job' and result.get('all_processes_closed') is True and
        result.get('validity') == 'valid' and result.get('execution') == 'completed' and
        type(result.get('returncode')) is int and result['returncode'] == 0 and result.get('child_resumed') is True and
        not result.get('descendants_terminated') and result.get('loaded_native_files_captured_by_this_wrapper') is False,
        'aggregate_owned_job_closed')
    c.need(result['job_name'] == owner['job_name'] == request['job_name'] and
        result['process_times']['creation_filetime'] == owner['creation_filetime'] and
        int(result['process_times']['exit_filetime']) > int(owner['creation_filetime']) and
        request['entry'] == {'path': str(entry), 'size': entry.stat().st_size, 'sha256': h.sha(entry.read_bytes())} and
        request['memory_bytes'] == memory and request['maximum_processes'] == processes and
        request['maximum_wall_seconds'] == wall and request['working_directory'] == str(original_folder or folder),
        'aggregate_owned_entry_or_limits')
    return result, owner, request


def retained_capture(execution):
    h = c.b.h;capture = h.read(execution/'group-capture.json')
    original = Path(capture['directory'])
    c.need(original.is_absolute() and original.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\GroupWorkers')),
           'aggregate_registry_original_scope')
    root = execution/'retained-group-registry';mapping = {};members = set()
    for row in capture['files']:
        source = Path(row['source_path']);path = h.member(execution, row['retained_relative'])
        c.need(source.is_relative_to(original) and source != original and path.is_relative_to(root) and
            path.relative_to(root) == source.relative_to(original) and str(source) not in mapping and
            row['retained_relative'] not in members and record(path) == {k: row[k] for k in ('bytes','sha256')},
            'aggregate_retained_registry_member')
        mapping[str(source)] = path;members.add(row['retained_relative'])
    actual = {p.relative_to(execution).as_posix() for p in root.rglob('*') if p.is_file()}
    c.need(actual == members and members, 'aggregate_retained_registry_inventory')
    return original, root, mapping


def group_capture(execution, report, source):
    h = c.b.h;original, retained, mapping = retained_capture(execution)
    directory = retained/'groups'/report['group_id']
    manifest = h.read(directory/'manifest.json');state = h.read(directory/'state.json')
    group = h.read(execution/'group-run.json');saved = h.read(directory/'run-result.json')
    c.need(manifest['group_id'] == group['group_id'] == report['group_id'] and
        [row['case_id'] for row in manifest['workers']] == c.CASES[1:] and
        len({row['job_name'] for row in manifest['workers']}) == 10 and
        group.get('all_owned_worker_jobs_closed') is True and group.get('all_workers_completed') is True and
        group.get('stop_reason') is None and state.get('state') == 'closed' and
        state['closure']['mode'] == 'owned_jobs_closed', 'aggregate_exact_closed_group')
    c.need({k:v for k,v in group.items() if k != 'reservation_closure'} == saved and
        group['reservation_closure']['closure'] == state['closure'] and
        group['reservation_closure']['all_owned_worker_jobs_closed'] is True and
        group['reservation_closure']['exceeded_reservation'] is False, 'aggregate_group_closure_capture')
    jobs = state['closure']['jobs']
    c.need(len(jobs) == 10 and {row['job_name'] for row in jobs} == {row['job_name'] for row in manifest['workers']} and
        all(row['pids'] == [] and row['kernel_state'] in ('opened_empty','object_absent') for row in jobs),
        'aggregate_kernel_jobs_closed')
    root_job, owner, _ = owned(execution/'controller-owner', source/c.b.h.SCRIPTS/'run_robustness_control_controller.py',
                               22*1024**3, 64, 216000)
    c.need(report['owned_controller_result'] == root_job and
        manifest['owner'] == {key: owner[key] for key in ('pid','executable','creation_filetime')}, 'aggregate_original_coordinator')
    for ordinal, worker in enumerate(manifest['workers']):
        folder = directory/('w'+str(ordinal))
        result, owner, _ = owned(folder, source/c.b.h.SCRIPTS/'run_robustness_control_slot.py',
            2*1024**3, 16, 86700, Path(worker['output']))
        registration = h.read(directory/('registration-'+str(ordinal)+'.json'))
        c.need(group['workers'][worker['case_id']] == result and result['job_name'] == worker['job_name'] and
            registration['binding'] == {'pid':owner['pid'],'executable':owner['executable'],
                'creation_filetime':owner['creation_filetime'],'job_name':worker['job_name']} and
            state['bindings'][worker['case_id']] == registration['binding'], 'aggregate_worker_registration')
    return manifest, directory, mapping


def group_boundary(gate, case, manifest, directory, mapping):
    h = c.b.h
    before, after = [h.read(gate/name) for name in ('native-group-admission-before.json','native-group-admission-after.json')]
    worker = next(row for row in manifest['workers'] if row['case_id'] == case)
    ordinal = c.CASES[1:].index(case)
    registration = h.read(directory/('registration-'+str(ordinal)+'.json'))
    c.need(before == after and before.get('execution_scope') == c.SCOPE and before.get('case_id') == case and
        before.get('group_id') == manifest['group_id'] and before.get('caller_kernel_job_membership_verified') is True and
        before.get('coordinator_lock_observed_held') is True and before.get('scientific_execution_authorized') is False and
        before['owner'] == manifest['owner'] and before['worker_binding'] == registration['binding'] and
        before['worker_binding']['job_name'] == worker['job_name'], 'aggregate_live_slot_admission')
    packed = h.read(gate/'external-inputs.bundle.json')
    members = {row['declaration']['name']: row['declaration'] for row in packed['members']}
    required = {'group_ticket','group_manifest','group_slot_registration','group_capability','group_runtime_inventory'}
    c.need({row['name'] for row in before['external_data_inputs']} == required, 'aggregate_group_boundary_roles')
    for row in before['external_data_inputs']:
        c.need(row == members.get(row['name']) and row['path'] in mapping and
            record(mapping[row['path']]) == {k: row[k] for k in ('bytes','sha256')}, 'aggregate_group_boundary_bytes')


def actual_fingerprints(folder, study, codec):
    rows = artifact_records(folder, study)
    for row in rows.values():
        if row.get('encoding') == 'qt-qcompress-frames-v1':
            reader = FramedArtifactReader(folder/row['path'], row)
            for _ in reader.chunks():pass
            reader.verification()
        else:
            c.need(type(row.get('raw_bytes')) is int and 0 < row['raw_bytes'] <= 64*1024**2, 'aggregate_metadata_budget')
            codec.payload(folder, row)
    return [{'path': row['path'], 'raw_bytes': row['raw_bytes'], 'raw_sha256': row['raw_sha256']}
            for row in sorted(rows.values(), key=lambda row: row['path'])]


def checked_reference(data, row):
    path = Path(row['path']).resolve(strict=True)
    c.need(path.is_relative_to(data/'Seals') and record(path) == {k: row[k] for k in ('bytes','sha256')}, 'aggregate_pointer_record')
    return path


def accounted(pool, ticket_path, pointer, root, expected_case, job=None):
    h = c.b.h;ticket = h.read(ticket_path)
    with pool.transaction() as db:
        row = db.execute('SELECT * FROM allocations WHERE token=?', (ticket['token'],)).fetchone()
        c.need(row is not None, 'aggregate_quantity_missing')
        row = dict(row);quantities = pool.quantities(db)
    c.need(row['state'] == 'committed' and row['root_commit'] == root and row['case_id'] == expected_case and
        row['actual'] == pointer['total_bytes'] <= row['requested'] and json.loads(row['ticket_record']) == record(ticket_path) and
        row['ticket_path'] == str(ticket_path) and ticket['owner_nonce'] == row['owner_nonce'] and
        ticket['root_commit'] == row['root_commit'] and ticket['case_id'] == row['case_id'] and
        ticket['attempt_id'] == row['attempt_id'] and pointer['attempt_relative'].split('/')[-1] == row['attempt_id'] and
        quantities['reserved_bytes']+quantities['committed_bytes'] <= quantities['capacity_bytes'], 'aggregate_quantity_commit')
    closure = json.loads(row['closure_record'])
    if job is None:
        c.need(ticket.get('purpose','native') == 'native' and closure == pointer, 'aggregate_native_quantity_closure')
    else:
        c.need(ticket['purpose'] == 'analysis' and closure['analysis_pointer'] == pointer and
               closure['owned_worker_result'] == job, 'aggregate_analysis_quantity_closure')


def initial_result():
    return {'kind': KIND, 'schema_version': 1, 'analysis_complete': False, 'models_executed': False,
        'training_performed': False, 'calibration_performed': False, 'primary_scientific_replicates': 0,
        'group_execution_accepted_for_P7_control': False, 'scientific_group_execution_accepted': False,
        'live_quantity_registry_rechecked': False, 'runtime_execution_authorized': False,
        'producer_sha256': c.b.h.sha(Path(__file__).read_bytes())}


def quantity_pool(condition, archive_only):
    c.need(type(archive_only) is bool, 'aggregate_explicit_archive_mode')
    if archive_only:return None
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    c.need(record(pool.directory/'capability.json') == condition['capacity_policy']['capability_record'], 'aggregate_capacity_policy')
    return pool


def readback(data, execution_pointer, seal, *, archive_only=False):
    """Strict complete read, with no report output or exception suppression."""
    h = c.b.h
    c.need(type(archive_only) is bool, 'aggregate_explicit_archive_mode')
    c.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'aggregate_server15_only')
    data, _, _ = seal.root_identity(data, h.ARCHIVE)
    result = initial_result()
    from run_robustness_control_controller import KIND as execution_kind, names
    from Scripts.StructTrain.AxoneTimeLearner.arbor_transfer_audit import producer_modules
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, runtime_content_identity, digest_json
    case_reader = h.load('P7_aggregate_case_reader', Path(__file__).with_name('Analyze-Server15RobustnessWindowControl.py'))
    batch = case_reader.load_batch_reader()
    pointer = h.verified_pointer(data, execution_pointer, seal, False)
    execution = h.member(data, pointer['attempt_relative']);report = h.read(execution/'result.json')
    execution_report(report)
    serial_path = checked_reference(data, report['cases']['serial_0']['native_pointer'])
    first = case_reader.native_case(data, serial_path, seal);source, declared = h.checked_source(first)
    control_runtime = h.read(first['gate']/'runtime.json')
    c.need((source/c.b.h.SCRIPTS/'robustness_control_aggregate.py').read_bytes() == Path(__file__).read_bytes(), 'aggregate_registered_producer')
    producer_modules(source, seal)
    plan = batch.source_document(source, declared, first['protocol']['control_plan_record'])
    condition = batch.source_document(source, declared, plan['condition_record']);ids = names(report['root_commit'], condition['id'])
    c.need(execution == data/'Experiments'/ids['execution'], 'aggregate_execution_attempt')
    pool = quantity_pool(condition, archive_only)
    request = h.read(execution/'worker-request.json')
    if pool is not None:
        accounted(pool, Path(request['tickets'][ids['execution']]), pointer, report['root_commit'],
            condition['id']+'_control_execution', report['owned_controller_result'])
    manifest, directory, mapping = group_capture(execution, report, source)
    serial_job, _, _ = owned(execution/'serial-process', source/c.b.h.SCRIPTS/'run_robustness_control_slot.py', 2*1024**3, 16, 86700)
    c.need(report['serial_owner'] == serial_job and report['serial_stop_reason'] is None, 'aggregate_serial_closure')
    runtimes = h.read(execution/'runtime-copies.json');private_dirs = set();native_jobs = set();summaries = {};pointers = []
    codec = h.load('P7_aggregate_codec', source/c.b.h.SCRIPTS/'Analyze-Server15CanonicalStudy.py')
    for case in c.CASES:
        row = report['cases'][case]
        c.need(not row.get('error') and row.get('reader_stop_reason') is None, 'aggregate_member_terminal')
        path = checked_reference(data, row['native_pointer']);native = case_reader.native_case(data, path, seal)
        rt = h.read(native['gate']/'runtime.json');current, _ = h.checked_source(native)
        c.need(native['case_id'] == case and current == source and rt['source_closure'] == control_runtime['source_closure'] and
            rt['source_closure']['root']['head'] == report['root_commit'], 'aggregate_one_compiled_source')
        process = batch.audit_process(native['gate']);native_process = h.read(native['gate']/'native-gate/process/result.json')
        c.need(native_process['job_name'] not in native_jobs, 'aggregate_reused_native_job');native_jobs.add(native_process['job_name'])
        directory_runtime = Path(runtimes[case]['directory']).resolve(strict=True)
        c.need(directory_runtime == data/'Runtime'/ids['cases'][case] and directory_runtime not in private_dirs and
            Path(rt['executable']['path']).parent == directory_runtime and inventory(directory_runtime) ==
            runtimes[case]['inventory'] == runtimes['serial_0']['inventory'], 'aggregate_private_runtime')
        private_dirs.add(directory_runtime)
        reader_job, _, _ = owned(execution/('reader-owner-'+case), source/c.b.h.SCRIPTS/'Analyze-Server15RobustnessWindowControl.py', 2*1024**3, 8, 3600)
        c.need(row['reader_owner'] == reader_job, 'aggregate_individual_reader_closure')
        analysis_path = checked_reference(data, row['analysis_pointer']);analysis = h.verified_pointer(data, analysis_path, seal, False)
        proof = h.read(h.member(data, analysis['attempt_relative'])/'result.json')
        c.need(proof.get('kind') == case_reader.KIND and proof.get('analysis_complete') is True and
            proof.get('case_id') == case and proof.get('native_execution_verified') is True and
            proof.get('source_commit') == report['root_commit'] and proof.get('native_manifest_sha256') == native['pointer']['manifest']['sha256'] and
            proof.get('producer_sha256') == h.sha((source/c.b.h.SCRIPTS/'Analyze-Server15RobustnessWindowControl.py').read_bytes()) and
            proof.get('process') == process and proof.get('runtime_content_sha256') == digest_json(runtime_content_identity(rt)), 'aggregate_individual_reader_identity')
        actual_parent = c.recheck(source, data, native['protocol'], condition, c.PREFIX+case, seal)
        c.need(proof['controlled_condition_id'] == condition['id'] and proof['actual_samples'] == plan['samples_per_case'] and
            proof['actual_windows'] == plan['windows_per_case'] and
            proof['P6_native_manifest_sha256'] == actual_parent['P6_native_manifest_sha256'] and
            proof['P6_analysis_manifest_sha256'] == actual_parent['P6_analysis_manifest_sha256'], 'aggregate_real_frozen_parent')
        folder = native['gate']/'native-gate/native/AxoneRobustnessWindowControl'/case
        study = h.read(folder/'study.json')
        c.need(study.get('engineering_control') is True and study.get('control_case_id') == case and
            study.get('control_plan_record') == native['protocol']['control_plan_record'], 'aggregate_control_study')
        c.need(actual_fingerprints(folder, study, codec) == proof['raw_artifact_fingerprints'], 'aggregate_independent_raw_bytes')
        if pool is not None:
            accounted(pool, Path(request['tickets'][ids['cases'][case]]), native['pointer'], report['root_commit'], condition['id'])
            accounted(pool, Path(request['tickets'][ids['readers'][case]]), analysis, report['root_commit'], condition['id']+'_control_reader', reader_job)
        if case != 'serial_0':group_boundary(native['gate'], case, manifest, directory, mapping)
        else:c.need(not (native['gate']/'native-group-admission-before.json').exists(), 'aggregate_serial_not_parallel')
        summaries[case] = proof;pointers += [(path,native['pointer'],True),(analysis_path,analysis,False)]
    parity = case_reader.parity(summaries)
    c.need(parity == report['parity_metadata'] and source_closure(source)['root']['head'] == report['root_commit'], 'aggregate_parity_and_source')
    for path, before, is_native in [(execution_pointer,pointer,False), *pointers]:
        c.need(h.verified_pointer(data, path, seal, is_native) == before, 'aggregate_archive_changed')
    producer_modules(source, seal)
    result.update(analysis_complete=True, group_execution_accepted_for_P7_control=True,
        live_quantity_registry_rechecked=not archive_only,
        independent_group_audit_complete=True, source_commit=report['root_commit'], actual_native_cases=11,
        maximum_verified_workers=10, controlled_condition_id=condition['id'], samples_per_case=plan['samples_per_case'],
        source_scope=plan['source_scope'], source_model_count=plan['source_model_count'], source_task_count=plan['source_task_count'],
        compiled_source_root=str(source), source_closure=control_runtime['source_closure'],
        runtime_inventory=runtimes['serial_0']['inventory'], runtime_content_sha256=summaries['serial_0']['runtime_content_sha256'],
        prospective_runtime_sha256=digest_json(runtime_content_identity(dict(control_runtime, loaded_process_files=None))),
        windows_per_case=plan['windows_per_case'], independent_raw_artifact_readback=True,
        execution_manifest_sha256=pointer['manifest']['sha256'], parity=parity,
        captured_registry_files=len(mapping), native_job_names=sorted(native_jobs), reader_dependencies=producer_modules(source, seal),
        runtime_and_registry_reservations_remain_held=True)
    return result


def analyze(data, execution_pointer, seal, output):
    h = c.b.h
    data, _, _ = seal.root_identity(data, h.ARCHIVE);output = output.resolve()
    c.need(output.is_relative_to(data/'Experiments') and not output.exists(), 'aggregate_fresh_output')
    output.mkdir()
    result = initial_result()
    try:result = readback(data, execution_pointer, seal)
    except Exception:result['error'] = traceback.format_exc()
    (output/'result.json').write_bytes(c.b.encode(result))
    print(json.dumps({key:result.get(key) for key in ('analysis_complete','actual_native_cases','error')}))
    return 0 if result['analysis_complete'] else 1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','execution-pointer','archive-adapter','output'):p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--archive-adapter-sha256', required=True)
    a = p.parse_args();sys.dont_write_bytecode = True
    os.environ['PATH'] = str(Path(c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    c.need(c.b.h.sha(a.archive_adapter.read_bytes()) == a.archive_adapter_sha256, 'aggregate_archive_adapter')
    return analyze(a.data_root, a.execution_pointer, c.b.h.load('P7_aggregate_sealer',a.archive_adapter), a.output)
