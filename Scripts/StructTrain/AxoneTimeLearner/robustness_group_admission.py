"""Bind a full P7 condition to its actual ten-worker slot and own 1+10 control.

Report semantics alone never admit a model. Full control archives, current
source/runtime, parent, permanent claim and disk ticket are read again.
"""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_native_contract as native
import robustness_control_aggregate as aggregate
import robustness_group_plan as plan
import robustness_primary_claim as claims
from main_capacity import DiskCapacity, record as digest
from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import private, record, load, write
from Scripts.StructTrain.TimeLearner.runtime import source_closure, runtime_content_identity, digest_json

h = native.h
SCOPE = 'P7_whole_window_batches_ten_workers_v1'
KIND = 'axone_robustness_group_scientific_binding'
GIB = 1024**3


def need(value, reason):
    if not value:
        raise ValueError('P7_group_'+reason)


def checked(row):
    need(type(row) is dict and set(row) == {'path','bytes','sha256'} and type(row['bytes']) is int and
         0 < row['bytes'] <= 1024**2 and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'file_record')
    path = private(row['path']).resolve(strict=True)
    need(record(path) == row, 'file_changed')
    return path


def control_summary(value, root, *, require_live_quantities=True):
    """Only a shape check; verify_control must read actual execution archives."""
    need(value.get('kind') == aggregate.KIND and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('analysis_complete') is True and value.get('group_execution_accepted_for_P7_control') is True and
         value.get('independent_group_audit_complete') is True and value.get('independent_raw_artifact_readback') is True and
         value.get('models_executed') is False and value.get('scientific_group_execution_accepted') is False and
         (value.get('live_quantity_registry_rechecked') is True or
          (require_live_quantities is False and value.get('live_quantity_registry_rechecked') is False)) and
         value.get('source_commit') == root and value.get('source_scope') == native.FULL and
         type(value.get('source_model_count')) is int and value['source_model_count'] == 310 and
         type(value.get('source_task_count')) is int and value['source_task_count'] == 16740 and
         type(value.get('actual_native_cases')) is int and value['actual_native_cases'] == 11 and
         type(value.get('maximum_verified_workers')) is int and value['maximum_verified_workers'] == 10,
         'full_own_control_required')


def verify_control(data, source, root, seal, analysis_path, execution_path, *, archive_only=False):
    need(type(archive_only) is bool, 'explicit_archive_mode')
    data = private(data).resolve(strict=True);source = private(source).resolve(strict=True)
    analysis_path = private(analysis_path).resolve(strict=True);execution_path = private(execution_path).resolve(strict=True)
    need(analysis_path.is_relative_to(data/'Seals') and execution_path.is_relative_to(data/'Seals') and
         source == Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8], 'control_source_and_pointer_scope')
    analysis = h.verified_pointer(data, analysis_path, seal, False)
    folder = h.member(data, analysis['attempt_relative']);saved = h.read(folder/'result.json')
    control_summary(saved, root)
    need(saved.get('stop_reason') is None and saved.get('execution_pointer_record') == record(execution_path) and
         saved.get('component_result_record') == digest(folder/'analysis/result.json'), 'owned_aggregate_record')
    component = h.read(folder/'analysis/result.json')
    job, _, request = aggregate.owned(folder/'owned-reader', source/h.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py',
                                     2*GIB, 8, 3600)
    expected_args = ['--data-root', str(data), '--execution-pointer', str(execution_path), '--archive-adapter',
        str(source/h.SCRIPTS/'Seal-Server15Attempt.py'), '--archive-adapter-sha256',
        digest(source/h.SCRIPTS/'Seal-Server15Attempt.py')['sha256'], '--output', str(folder/'analysis')]
    need(saved.get('owned_reader_result') == job and request['arguments'] == expected_args and
         all(saved.get(key) == value for key, value in component.items()), 'owned_aggregate_entry')
    # This full independent read is deliberate: green summary flags are not a cache grant.
    actual = aggregate.readback(data, execution_path, seal, archive_only=archive_only)
    omitted = {'reader_dependencies', 'live_quantity_registry_rechecked'}
    need({k:v for k,v in component.items() if k not in omitted} ==
         {k:v for k,v in actual.items() if k not in omitted}, 'actual_control_differs_from_saved_analysis')
    control_summary(actual, root, require_live_quantities=not archive_only)
    for row in component['reader_dependencies']:
        raw = h.member(source, row['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
        need(h.sha(raw) == row['canonical_lf_sha256'], 'control_reader_changed')
    need(actual['compiled_source_root'] == str(source) and source_closure(source) == actual['source_closure'],
         'actual_compiled_source_changed')
    if not archive_only:
        config = h.read(h.member(source, h.read(source/aggregate.c.PLAN)['condition_record']['workspace_path']))
        pool = DiskCapacity(config['capacity_policy']['registry_directory'])
        ticket = data/'Reservations/MainDisk'/(folder.name+'.json')
        aggregate.accounted(pool, ticket, analysis, root, config['id']+'_control_aggregate', job)
    need(h.verified_pointer(data, analysis_path, seal, False) == analysis, 'control_analysis_changed')
    return dict(kind='axone_robustness_group_control_admission', schema_version=1, source_commit=root,
        runtime_execution_authorized=not archive_only, live_quantity_registry_rechecked=not archive_only,
        control_analysis_pointer=record(analysis_path), control_execution_pointer=record(execution_path),
        control_manifest_sha256=analysis['manifest']['sha256'], runtime_inventory=actual['runtime_inventory'],
        runtime_content_sha256=actual['runtime_content_sha256'], source_closure=actual['source_closure'],
        prospective_runtime_sha256=actual['prospective_runtime_sha256'],
        controlled_condition_id=actual['controlled_condition_id'], samples_per_case=actual['samples_per_case'],
        windows_per_case=actual['windows_per_case'], workers=10, models_executed_by_verifier=False)


def recipe_valid(recipe, selected):
    native.declared_tests(recipe)
    need(recipe['scope'] == native.FULL and selected in recipe['expected_test_ids'], 'full_condition_recipe')


def runtime_valid(runtime, control):
    # Before Native starts, loaded DLLs have not yet been observed. Compare
    # the complete prospective identity; after capture also compare its DLLs.
    prospective = dict(runtime, loaded_process_files=None)
    need(runtime['source_closure'] == control['source_closure'] and
         digest_json(runtime_content_identity(prospective)) == control['prospective_runtime_sha256'],
         'compiled_runtime_identity')
    if runtime['loaded_process_files'] is not None:
        need(digest_json(runtime_content_identity(runtime)) == control['runtime_content_sha256'], 'captured_runtime_identity')


def declared_group(group, manifest):
    pending = plan.pending(group)
    need([row['case_id'] for row in manifest['workers']] ==
         [row['case_id'] for row in pending['declared_tasks']] and len(manifest['workers']) == 10,
         'exact_declared_ten_slots')
    return pending


def binding_valid(path, spec, seal, expected_condition=None, manifest=None):
    binding = load(private(path))
    need(type(binding) is dict and set(binding) == {'kind','schema_version','condition','group_plan',
        'control_analysis_pointer','control_execution_pointer','primary_claim','capacity_ticket'} and
        binding.get('kind') == KIND and type(binding.get('schema_version')) is int and binding['schema_version'] == 1,
        'binding_schema')
    source = private(spec['source_root']).resolve(strict=True);data = private(spec['data_root']).resolve(strict=True)
    condition_path = checked(binding['condition']);group_path = checked(binding['group_plan'])
    need(condition_path.is_relative_to(source) and group_path.is_relative_to(source) and
         (expected_condition is None or condition_path == Path(expected_condition).resolve(strict=True)), 'bound_source_paths')
    condition = load(condition_path);recipe = load(spec['protocol']);recipe_valid(recipe, spec['test_id'])
    native.condition_valid(recipe, condition, spec['test_id'])
    need(condition_path == source/native.OUTPUT/'conditions'/(condition['id']+'.json') and
         spec['memory_bytes'] == condition['execution_limits']['maximum_memory_bytes'] and
         spec['wall_seconds'] == condition['execution_limits']['maximum_wall_seconds'], 'exact_native_limits')
    group = load(group_path);selection = plan.pending(group)
    need(group_path == source/native.BASE/'window-group-plan-v1/groups'/(group['id']+'.json'), 'group_source_path')
    if manifest is not None:declared_group(group, manifest)
    chosen = [row for row in selection['declared_tasks'] if row['case_id'] == condition['id']]
    need(len(chosen) == 1 and checked_source_record(source, chosen[0]['condition_record']) == condition_path and
         checked_source_record(source, chosen[0]['protocol_record']) == Path(spec['protocol']).resolve(strict=True),
         'condition_and_recipe_in_declared_group')
    native.recheck(source, data, recipe, condition, spec['test_id'], seal)
    parent = claims.from_source(source, condition);attempt = Path(spec['output']).name
    claim = checked(binding['primary_claim'])
    need(claim == claims.existing(claims.REGISTRY, condition, parent, spec['source_root_commit'], attempt), 'permanent_primary_claim')
    ticket = checked(binding['capacity_ticket'])
    need(ticket.is_relative_to(data/'Reservations/MainDisk'), 'native_quantity_ticket_scope')
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    need(digest(pool.directory/'capability.json') == condition['capacity_policy']['capability_record'] and
         pool.capability['storage_id'] == h.ARCHIVE and Path(pool.capability['disk_root']).resolve(strict=True) == data,
         'quantity_capability')
    pool.admit(ticket, case_id=condition['id'], root_commit=spec['source_root_commit'], storage_id=h.ARCHIVE,
               minimum_bytes=condition['execution_limits']['maximum_primary_bytes']+GIB, purpose='native')
    admission = verify_control(data, source, spec['source_root_commit'], seal,
                               checked(binding['control_analysis_pointer']), checked(binding['control_execution_pointer']))
    need(admission['runtime_execution_authorized'] is True and admission['live_quantity_registry_rechecked'] is True,
         'archival_control_cannot_admit_new_native')
    need(common.inventory(spec['runtime']) == admission['runtime_inventory'] and
         condition['samples'] <= admission['samples_per_case'], 'controlled_runtime_or_batch_size')
    return binding, admission


def checked_source_record(source, ref):
    path = h.member(source, ref['workspace_path'])
    need(native.record(ref['workspace_path'], path.read_bytes()) == ref, 'declared_group_source_changed')
    return path


def prepare_tickets(reservation, manifest, specifications, bindings, seal):
    need(len(manifest['workers']) == 10 and set(bindings) == set(specifications), 'all_ten_bindings')
    common.specifications_valid(specifications, manifest, _recipe_validator=recipe_valid)
    directory = reservation.directory/'groups'/manifest['group_id'];extra = {};declared = None
    for ordinal, worker in enumerate(manifest['workers']):
        case = worker['case_id'];value = bindings[case]
        if declared is None:declared = value['group_plan']
        need(value['group_plan'] == declared, 'mixed_group_declarations')
        path = directory/('scientific-binding-'+str(ordinal)+'.json');write(path, value)
        binding_valid(path, specifications[case], seal, manifest=manifest)
        extra[case] = {'scientific_binding': record(path)}
    return common._prepare_tickets(reservation, manifest, specifications, scope=SCOPE, schema_version=2,
                                  recipe_validator=recipe_valid, extra=extra)


def admit(path, *, main_condition, **args):
    source = Path(args['source_root']).resolve(strict=True)
    seal = h.load('P7_group_sealer', source/h.SCRIPTS/'Seal-Server15Attempt.py');captured = {}
    def check(ticket, recipe):
        binding_path = checked(ticket['scientific_binding'])
        directory = Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent == directory and ticket['case_id'] == load(main_condition)['id'], 'bound_group_slot')
        spec = dict(source_root=args['source_root'], source_root_commit=args['source_root_commit'],
            data_root=args['data_root'], protocol=args['protocol'], test_id=args['selected_test_id'],
            runtime=args['runtime'], output=args['output'], memory_bytes=args['memory_bytes'], wall_seconds=args['wall_seconds'])
        captured['binding'], captured['control'] = binding_valid(binding_path, spec, seal,
            expected_condition=main_condition, manifest=load(directory/'manifest.json'))
        runtime = load(Path(args['output'])/'runtime.json')
        runtime_valid(runtime, captured['control'])
        captured['path'] = binding_path
    value = common._admit(path, **args, scope=SCOPE, schema_version=2, binding_validator=check)
    value.update(scientific_condition_admitted=True, scientific_execution_authorized=True,
                 training_attested=False, control_admission=captured['control'])
    value['external_data_inputs'] += [{'name':'P7_group_scientific_binding', **record(captured['path'])}]
    return value
