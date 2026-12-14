"""Read closed P7 worker evidence from retained archives, never live registries."""
import base64
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_group_admission as admission
import robustness_group_plan as plan
import robustness_control_aggregate as control
from main_capacity import record
from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate

h = admission.h
KIND = 'axone_robustness_native_group_execution'
COORDINATOR = 'run_robustness_native_group.py'
GIB = 1024**3


def need(value, reason):
    if not value:
        raise ValueError('P7_archived_group_'+reason)


def header(value, root):
    need(value.get('kind') == KIND and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('root_commit') == root and value.get('analysis_complete') is True and
         value.get('native_group_complete') is True and value.get('all_owned_worker_jobs_closed') is True and
         value.get('independent_group_audit_complete') is False and value.get('scientific_matrix_complete') is False and
         type(value.get('cases')) is dict and len(value['cases']) == 10 and
         len({row['native_pointer']['path'] for row in value['cases'].values()}) == 10, 'closed_native_stage_only')


def packed_members(gate):
    verify_gate(gate)
    packed = h.read(gate/'external-inputs.bundle.json');values = {}
    for member in packed['members']:
        row = member['declaration']
        need(row['name'] not in values, 'duplicate_input_role')
        values[row['name']] = (row, base64.b64decode(member['base64'], validate=True))
    return values


def same_record(row, path):
    need(type(row) is dict and set(row) == {'path','bytes','sha256'} and type(row['bytes']) is int and
         row['bytes'] > 0 and record(path) == {k:row[k] for k in ('bytes','sha256')}, 'retained_file_changed')


def boundary(before, after, manifest, registration, case):
    need(before == after and before.get('kind') == 'axone_native_group_slot_admission' and
         type(before.get('schema_version')) is int and before['schema_version'] == 2 and
         before.get('execution_scope') == admission.SCOPE and before.get('case_id') == case and
         before.get('group_id') == manifest['group_id'] and before.get('scientific_condition_admitted') is True and
         before.get('scientific_execution_authorized') is True and before.get('training_attested') is False and
         before.get('caller_kernel_job_membership_verified') is True and before.get('coordinator_lock_observed_held') is True and
         type(before.get('caller_pid')) is int and before['caller_pid'] > 0 and
         before.get('owner') == manifest['owner'] and before.get('worker_binding') == registration['binding'],
         'actual_before_after_slot_admission')


def startup(folder, manifest, source):
    owner, request = [h.read(folder/name) for name in ('coordinator-owned-process.json','coordinator-request.json')]
    entry = source/h.SCRIPTS/COORDINATOR
    need(manifest['owner'] == {key:owner[key] for key in ('pid','executable','creation_filetime')} and
         owner.get('suspended_until_limits_applied') is True and
         owner['job_name'] == request['job_name'] and re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}', owner['job_name']) and
         request['entry'] == {'path':str(entry),'size':entry.stat().st_size,'sha256':h.sha(entry.read_bytes())} and
         request['memory_bytes'] == 22*GIB and request['maximum_processes'] == 64 and
         request['maximum_wall_seconds'] == 216000, 'original_coordinator_startup')
    # Native stage closes the ten worker Jobs. Its coordinator may still run
    # the readers; no closed-coordinator assertion is made at this boundary.


def native_stage(data, pointer_path, source, root, seal):
    pointer = h.verified_pointer(data, pointer_path, seal, False)
    folder = h.member(data, pointer['attempt_relative']);report = h.read(folder/'result.json');header(report, root)
    need(report.get('producer_sha256') == h.sha((source/h.SCRIPTS/COORDINATOR).read_bytes()), 'native_stage_producer')
    original, retained, mapping = control.retained_capture(folder)
    directory = retained/'groups'/report['group_id']
    manifest, state = [h.read(directory/name) for name in ('manifest.json','state.json')]
    run = h.read(folder/'group-run.json');saved = h.read(directory/'run-result.json')
    need(manifest['group_id'] == report['group_id'] == run['group_id'] and len(manifest['workers']) == 10 and
         {row['case_id'] for row in manifest['workers']} == set(report['cases']) and
         run.get('all_owned_worker_jobs_closed') is True and run.get('all_workers_completed') is True and
         run.get('stop_reason') is None and state.get('state') == 'closed' and state['closure']['mode'] == 'owned_jobs_closed' and
         {k:v for k,v in run.items() if k != 'reservation_closure'} == saved and
         run['reservation_closure']['closure'] == state['closure'] and
         run['reservation_closure']['all_owned_worker_jobs_closed'] is True and
         run['reservation_closure']['exceeded_reservation'] is False, 'retained_closed_group')
    jobs = state['closure']['jobs']
    need(len(jobs) == 10 and len({row['job_name'] for row in manifest['workers']}) == 10 and
         {row['job_name'] for row in jobs} == {row['job_name'] for row in manifest['workers']} and
         all(row['pids'] == [] and row['kernel_state'] in ('opened_empty','object_absent') for row in jobs),
         'all_ten_kernel_jobs_closed')
    startup(folder, manifest, source)
    for ordinal, worker in enumerate(manifest['workers']):
        case = worker['case_id'];job, owner, _ = control.owned(directory/('w'+str(ordinal)), source/h.SCRIPTS/COORDINATOR,
            2*GIB, 16, 86700, original_folder=Path(worker['output']))
        registration = h.read(directory/('registration-'+str(ordinal)+'.json'))
        need(run['workers'][case] == job and job['job_name'] == worker['job_name'] and
             registration['binding'] == {'pid':owner['pid'],'executable':owner['executable'],
                 'creation_filetime':owner['creation_filetime'],'job_name':worker['job_name']} and
             state['bindings'][case] == registration['binding'], 'actual_closed_worker_binding')
    return pointer, folder, report, manifest, directory, mapping, original


def readback(data, native, source, condition, root, seal, group_pointer):
    need(group_pointer is not None, 'full_scope_requires_closed_native_group_pointer')
    pointer, folder, report, manifest, directory, mapping, original = native_stage(data, group_pointer, source, root, seal)
    case = condition['id'];need(case in report['cases'], 'case_missing_from_group')
    row = report['cases'][case]['native_pointer'];same_record(row, native['pointer_path'])
    need(Path(row['path']).resolve(strict=True) == native['pointer_path'], 'different_native_case_pointer')
    ordinal = [worker['case_id'] for worker in manifest['workers']].index(case)
    registration = h.read(directory/('registration-'+str(ordinal)+'.json'))
    gate = native['gate'];before, after = [h.read(gate/name) for name in ('native-group-admission-before.json','native-group-admission-after.json')]
    boundary(before, after, manifest, registration, case)
    packed = packed_members(gate)
    required = {'group_ticket','group_manifest','group_slot_registration','group_capability','group_runtime_inventory',
                'P7_group_scientific_binding'}
    need({entry['name'] for entry in before['external_data_inputs']} == required, 'all_group_input_roles')
    for entry in before['external_data_inputs']:
        need(entry['name'] in packed and packed[entry['name']][0] == entry and entry['path'] in mapping,
             'group_role_not_captured')
        same_record({k:entry[k] for k in ('path','bytes','sha256')}, mapping[entry['path']])
        need(packed[entry['name']][1] == mapping[entry['path']].read_bytes(), 'retained_input_bytes_changed')
    binding = json.loads(packed['P7_group_scientific_binding'][1]);ticket = json.loads(packed['group_ticket'][1])
    need(binding.get('kind') == admission.KIND and type(binding.get('schema_version')) is int and binding['schema_version'] == 1 and
         ticket.get('schema_version') == 2 and ticket.get('execution_scope') == admission.SCOPE and
         ticket.get('case_id') == case and ticket.get('group_id') == manifest['group_id'] and
         ticket['source_root_commit'] == root and ticket['source_root'] == str(source) and
         ticket['scientific_binding'] == {k:packed['P7_group_scientific_binding'][0][k] for k in ('path','bytes','sha256')},
         'ticket_and_scientific_binding')
    group_path = Path(binding['group_plan']['path']).resolve(strict=True)
    group_base = source/admission.native.BASE/'window-group-plan-v1/groups'
    need(group_path.parent == group_base, 'group_declaration_source_scope')
    same_record(binding['group_plan'], group_path)
    group = h.read(group_path);admission.declared_group(group, manifest)
    need(group_path.name == group['id']+'.json', 'group_declaration_identity')
    condition_path = h.member(source, admission.native.OUTPUT+'conditions/'+case+'.json')
    same_record(binding['condition'], condition_path)
    need(binding['condition']['path'] == str(condition_path) and h.read(condition_path) == condition, 'captured_condition_changed')
    chosen = next(task for task in group['tasks'] if task['case_id'] == case)
    protocol_path = admission.checked_source_record(source, chosen['protocol_record'])
    need(h.read(protocol_path) == native['protocol'], 'captured_recipe_changed')
    same_record(ticket['protocol'], protocol_path)
    runtime = h.read(gate/'runtime.json')
    need(ticket['selected_test_id'] == admission.native.PREFIX+case and ticket['registry_directory'] == str(original) and
        ticket['protocol']['path'] == str(protocol_path) and ticket['output_directory'] == str(gate) and ticket['runtime_directory'] ==
        str(Path(runtime['executable']['path']).parent) and ticket['data_root'] == str(data) and
        ticket['archive_id'] == h.ARCHIVE and ticket['memory_bytes'] == condition['execution_limits']['maximum_memory_bytes'] and
        ticket['wall_seconds'] == condition['execution_limits']['maximum_wall_seconds'] and
        ticket['runtime_inventory'] == {k:packed['group_runtime_inventory'][0][k] for k in ('path','bytes','sha256')},
        'actual_ticket_paths_and_limits')
    need(ticket['slot_lock'] == before['slot_lock'] == str(original/'groups'/manifest['group_id']/('native-'+str(ordinal)+'.lock')),
         'actual_slot_lock_path')
    for key, role in [('primary_claim','P7_primary_claim'), ('capacity_ticket','main_capacity_ticket')]:
        need(role in packed and binding[key] == {k:packed[role][0][k] for k in ('path','bytes','sha256')},
             'captured_claim_or_quantity_ticket')
    control_paths = []
    for key in ('control_analysis_pointer','control_execution_pointer'):
        path = Path(binding[key]['path']).resolve(strict=True);same_record(binding[key], path)
        need(path.is_relative_to(data/'Seals'), 'control_pointer_scope');control_paths.append(path)
    actual = admission.verify_control(data, source, root, seal, *control_paths, archive_only=True)
    ignored = {'runtime_execution_authorized','live_quantity_registry_rechecked'}
    need({k:v for k,v in actual.items() if k not in ignored} ==
         {k:v for k,v in before['control_admission'].items() if k not in ignored}, 'captured_control_differs_from_actual_archives')
    admission.runtime_valid(runtime, actual)
    need(h.verified_pointer(data, group_pointer, seal, False) == pointer, 'group_changed_during_analysis')
    return {'kind':'axone_robustness_archived_group_readback','schema_version':1,'case_id':case,
        'group_id':manifest['group_id'],'closed_workers_verified':10,'this_case_native_pointer_bound':True,
        'group_manifest_sha256':pointer['manifest']['sha256'],'control_manifest_sha256':actual['control_manifest_sha256'],
        'captured_input_roles_verified':len(required),'live_quantity_registry_required':False,
        'runtime_execution_authorized':False,'all_group_scientific_results_attested':False}
