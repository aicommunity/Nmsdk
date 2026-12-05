"""One whole P7 batch, serial plus ten parallel engineering replays; no Train."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_native_contract as native
import robustness_runtime_projection as runtime

b = runtime.b
KIND = 'axone_robustness_window_control_contract'
PROTOCOL = 'P7-window-1plus10-control-v1'
PREFIX = 'P7Control/AxoneRobustnessWindowControl.ReplaysOneWholeFrozenParentBatch/'
BASE = b.BASE+'window-control-v1/'
PLAN = BASE+'plan.json'
CONTRACT = BASE+'native-contract.json'
CASES = ['serial_0', *['parallel_'+str(i) for i in range(10)]]
SCOPE = 'P7_whole_window_batch_engineering_control_only'
CODE = [b.h.SCRIPTS+n for n in ('robustness_window_control.py', 'Analyze-Server15RobustnessWindowControl.py',
                               'run_robustness_control_slot.py', 'run_robustness_control_controller.py',
                               'robustness_control_aggregate.py', 'Analyze-Server15RobustnessControlAggregate.py',
                               'run_robustness_control_aggregate.py')]


def need(value, reason):
    if not value:
        raise ValueError('P7_control_'+reason)


def quantity_commit_valid(value):
    need(value.get('exceeded_reservation') is False and value.get('over_capacity') is False, 'quantity_commit_overrun')


def select_control(load, selected=None):
    """Select over the complete published scope, without changing its tasks."""
    index, shards, _ = selected or native.selectors(load)
    full = index['scope'] == b.FULL
    need(index['scope'] in (b.FULL, b.ENGINEERING) and
        index['model_count'] == (310 if full else 1) and len(shards) == (66 if full else 1) and
        index['task_count'] == (16740 if full else 54), 'complete_source_scope')
    chosen = None
    seen = set()
    for number, shard in enumerate(shards):
        path = runtime.PROTOCOLS+f'shard{number:03d}.json'
        raw_recipe = load(path);recipe = json.loads(raw_recipe)
        native.declared_tests(recipe)
        need(recipe['scope'] == index['scope'] and recipe['shard_index'] == number and
            recipe['bound_condition_ids'] == [row['id'] for row in shard['tasks']], 'source_shard_recipe')
        for task in shard['tasks']:
            ref = task['record'];raw = load(ref['workspace_path'])
            need(b.record(ref['workspace_path'], raw) == ref, 'condition_bytes')
            condition = json.loads(raw)
            # The entire recipe was checked once above. Rechecking its full
            # source inventory for each of 16740 conditions adds no evidence.
            need(condition.get('kind') == 'axone_robustness_window_batch_configuration' and
                type(condition.get('schema_version')) is int and condition['schema_version'] == 1 and
                condition.get('runtime_execution_allowed') is True and condition.get('id') == task['id'] and
                condition.get('archive_id') == b.h.ARCHIVE and condition.get('data_root') == b.DATA and
                condition.get('model_id') == task['id'].rsplit('__', 1)[0] and task['id'] not in seen,
                'selected_source_condition')
            runtime.configuration_valid(condition)
            seen.add(task['id'])
            candidate = (condition, ref, path, raw_recipe, recipe)
            key = lambda row: (row[0]['samples'], row[0]['root_windows'], row[0]['id'])
            if chosen is None or key(candidate) > key(chosen):chosen = candidate
    need(len(seen) == index['task_count'] and chosen is not None, 'complete_unique_candidates')
    return index, chosen


def declaration_files(load, selected=None):
    index, chosen = select_control(load, selected)
    condition, ref, original_path, original_raw, original = chosen
    plan = {'kind': 'axone_robustness_window_control_plan', 'schema_version': 1,
        'runtime_execution_allowed': True, 'engineering_only': True, 'primary_scientific_replicates': 0,
        'source_scope': index['scope'], 'source_model_count': index['model_count'],
        'source_task_count': index['task_count'],
        'case_ids': list(CASES), 'parallel_workers': 10, 'controlled_condition_id': condition['id'],
        'condition_record': ref, 'native_parent_protocol_record': b.record(original_path, original_raw),
        'source_index_record': b.record(b.OUTPUT+'index.json', load(b.OUTPUT+'index.json')),
        'selection_rule': 'maximum_samples_then_windows_then_case_id',
        'windows_per_case': condition['root_windows'], 'samples_per_case': condition['samples'],
        'same_physical_run_id_for_all_aliases': condition['id']}
    raw = b.encode(plan)
    refs = {r['workspace_path']: r for r in original['source_records']}
    refs[original_path] = native.canonical_record(original_path, original_raw)
    refs[PLAN] = native.canonical_record(PLAN, raw)
    recipe = {'kind': KIND, 'schema_version': 1, 'protocol_id': PROTOCOL,
        'runtime_execution_allowed': True, 'engineering_only': True, 'primary_scientific_replicates': 0,
        'source_scope': index['scope'], 'source_model_count': index['model_count'],
        'source_task_count': index['task_count'],
        'controlled_condition_id': condition['id'], 'control_plan_record': b.record(PLAN, raw),
        'expected_test_ids': [PREFIX+case for case in CASES],
        'source_records': [refs[name] for name in sorted(refs)]}
    declared_tests(recipe)
    need(len(raw) <= 1024**2 and len(b.encode(recipe)) <= 1024**2, 'published_file_size')
    return {PLAN: raw, CONTRACT: b.encode(recipe)}


def declared_tests(recipe, partition='all'):
    need(recipe.get('kind') == KIND and type(recipe.get('schema_version')) is int and recipe['schema_version'] == 1 and
         recipe.get('protocol_id') == PROTOCOL and recipe.get('runtime_execution_allowed') is True and
         recipe.get('engineering_only') is True and type(recipe.get('primary_scientific_replicates')) is int and
         recipe['primary_scientific_replicates'] == 0 and partition == 'all', 'recipe_scope')
    need(recipe.get('expected_test_ids') == [PREFIX+case for case in CASES] and
         type(recipe.get('controlled_condition_id')) is str, 'all_eleven_cases')
    need((recipe.get('source_scope'), recipe.get('source_model_count'), recipe.get('source_task_count')) in
         ((b.ENGINEERING, 1, 54), (b.FULL, 310, 16740)) and
         type(recipe.get('source_model_count')) is int and type(recipe.get('source_task_count')) is int,
         'source_scope_not_scientific_admission')
    native.identifier(recipe['controlled_condition_id'])
    refs = recipe.get('source_records')
    need(type(refs) is list and len({r['workspace_path'] for r in refs}) == len(refs) and
         set(native.OWN+CODE+[PLAN]) <= {r['workspace_path'] for r in refs}, 'code_and_plan_dependencies')
    need(recipe['control_plan_record']['workspace_path'] == PLAN, 'plan_path')
    return recipe['expected_test_ids']


def condition_valid(recipe, condition, selected):
    declared_tests(recipe)
    need(selected in recipe['expected_test_ids'] and condition.get('id') == recipe['controlled_condition_id'], 'selected_alias_or_parent')
    runtime.configuration_valid(condition)


def execution_scope(recipe, selected, group_ticket):
    declared_tests(recipe)
    need(selected in recipe['expected_test_ids'], 'selected_alias')
    serial = selected == PREFIX+'serial_0'
    need((serial and group_ticket is None) or (not serial and group_ticket is not None), 'serial_or_owned_ten_group')


def recheck(source, data, recipe, condition, selected, seal):
    condition_valid(recipe, condition, selected)
    def load(name):return b.h.member(source, name).read_bytes()
    generated = declaration_files(load)
    need(json.loads(generated[CONTRACT]) == recipe and generated[PLAN] == load(PLAN), 'published_control_changed')
    plan = json.loads(generated[PLAN]);ref = plan['condition_record']
    need(b.record(ref['workspace_path'], load(ref['workspace_path'])) == ref and
         json.loads(load(ref['workspace_path'])) == condition, 'controlled_condition_changed')
    original_ref = plan['native_parent_protocol_record'];original_raw = load(original_ref['workspace_path'])
    need(b.record(original_ref['workspace_path'], original_raw) == original_ref, 'original_native_recipe_changed')
    parent = native.recheck(source, data, json.loads(original_raw), condition, native.PREFIX+condition['id'], seal)
    return dict(parent, engineering_control_only=True, primary_scientific_replicates=0,
                control_case_id=selected[len(PREFIX):], control_plan_record=recipe['control_plan_record'])


def prepare_tickets(reservation, manifest, specifications):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    need([w['case_id'] for w in manifest['workers']] == CASES[1:], 'exact_ten_parallel_slots')
    def check(recipe, selected):
        declared_tests(recipe)
        need(selected in [PREFIX+case for case in CASES[1:]], 'parallel_recipe_case')
    return common._prepare_tickets(reservation, manifest, specifications, scope=SCOPE, schema_version=1,
                                   recipe_validator=check)


def admit_group(path, **args):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load
    def check(ticket, recipe):
        declared_tests(recipe)
        directory = Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        manifest = load(directory/'manifest.json')
        need([w['case_id'] for w in manifest['workers']] == CASES[1:] and
             ticket['case_id'] in CASES[1:] and args['selected_test_id'] == PREFIX+ticket['case_id'], 'exact_ten_parallel_slots')
    return common._admit(path, **args, scope=SCOPE, schema_version=1, binding_validator=check)
