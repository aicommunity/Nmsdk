"""Bind one genuine P4 condition to a live ten-worker slot after real parity."""
from __future__ import annotations

from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import io
import os
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace

from . import native_group_admission as common
from . import main_training_claim as claims
from .main_capacity import DiskCapacity
from .main_execution_budget import guarded_selection, validate_limits
from .windows_group_reservation import load, need, private, record, write
from ..TimeLearner.runtime import source_closure

GIB = 1024**3
ARCHIVE = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCOPE = 'main_axone_training_ten_workers_v1'
PROFILE = 'main-ten-workers-native-1GiB-v1'
TEN_ROOT = '039cc70ef5406b62e54f9e1208ce9a4a7dc756f1'
TEN_ANALYSIS = 'native-group-control-'+TEN_ROOT[:8]+'-analysis-01'
TEN_EXECUTION = 'native-group-control-'+TEN_ROOT[:8]+'-execution-01'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def recipe_valid(recipe, selected):
    need(type(selected) is str and recipe.get('kind') == 'axone_main_training_contract' and
         recipe.get('protocol_id') == 'P4-main-axone-training-v3' and
         recipe.get('runtime_execution_allowed') is True and selected in recipe.get('expected_test_ids', []) and
         selected.startswith('P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'), 'main_group_training_recipe')


def control_summary(proof, *, control_root_commit=TEN_ROOT):
    """Check report semantics only. This function never admits execution."""
    need(type(control_root_commit) is str and re.fullmatch('[0-9a-f]{40}', control_root_commit),
         'main_group_control_exact_source_required')
    need(proof.get('kind') == 'axone_native_group_control_analysis' and type(proof.get('schema_version')) is int and proof['schema_version'] == 1 and
         proof.get('analysis_complete') is True and proof.get('group_execution_accepted_for_m4_control') is True and
         type(proof.get('maximum_verified_workers')) is int and proof['maximum_verified_workers'] == 10 and
         type(proof.get('actual_native_cases')) is int and proof['actual_native_cases'] == 11 and
         type(proof.get('windows')) is int and proof['windows'] == 99 and
         type(proof.get('samples_per_window')) is int and proof['samples_per_window'] == 30001 and
         proof.get('source_commit') == control_root_commit and proof.get('ten_native_processes_overlapped') is True and
         proof.get('all_declared_native_processes_overlapped') is True and
         proof.get('all_parallel_physical_traces_equal_serial_and_legacy') is True and
         proof.get('models_executed_by_reader') is False, 'main_group_full_ten_control_required')
    names = ['serial_0', *['parallel_'+str(i) for i in range(10)]]
    intervals = proof.get('native_process_intervals_filetime')
    need(type(intervals) is dict and set(intervals) == set(names) and all(type(v) is list and len(v) == 2 and
         all(type(x) is int for x in v) and 0 < v[0] < v[1] for v in intervals.values()), 'main_group_control_intervals')
    parallel = [intervals[n] for n in names[1:]]
    need(intervals['serial_0'][1] <= min(v[0] for v in parallel) and
         max(v[0] for v in parallel) < min(v[1] for v in parallel), 'main_group_control_overlap')
    rows = proof.get('trace_rows')
    need(type(rows) is list and len(rows) == 11 and {r['case_id'] for r in rows} == set(names) and
         all(r['windows'] == 9 and r['samples_per_window'] == 30001 and len(r['trace_sha256']) == 18 and
             all(type(s) is str and re.fullmatch('[0-9a-f]{64}', s) for s in r['trace_sha256']) for r in rows) and
         all(r['trace_sha256'] == rows[0]['trace_sha256'] for r in rows), 'main_group_control_trace_inventory')
    return {'native_cases': 11, 'windows': 99, 'workers': 10, 'metadata_only': True,
            'execution_authorized': False}


def _git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    return subprocess.check_output([GIT, '-C', str(repo), *args], env=env, creationflags=0x08000000).decode().strip()


def execution_parent_path(data, proof, *, control_root_commit=TEN_ROOT):
    """Locate the unique execution actually referenced by the verified analysis."""
    need(type(control_root_commit) is str and re.fullmatch('[0-9a-f]{40}', control_root_commit),
         'main_group_execution_parent_root')
    digest=proof.get('execution_manifest_sha256')
    need(type(digest) is str and re.fullmatch('[0-9a-f]{64}',digest),'main_group_execution_parent_digest')
    data=private(data).resolve(strict=True);prefix='native-group-control-'+control_root_commit[:8]+'-execution-'
    matches=[]
    for path in sorted((data/'Seals').glob(prefix+'[0-9][0-9]/pointer.archive.json')):
        value=load(private(path));name=path.parent.name
        if value.get('manifest',{}).get('sha256')!=digest:continue
        need(int(name[-2:])>=1 and value.get('attempt_relative')=='Experiments/'+name and
            value.get('manifest_relative')=='Seals/'+name+'/manifest.json' and
            value.get('status',{}).get('role')=='analysis' and value['status'].get('analysis_complete') is True,
            'main_group_execution_parent_scope')
        matches.append(path)
    need(len(matches)==1,'main_group_unique_referenced_execution_required')
    return matches[0]


def verify_control(data, source, root_commit, seal, pointer_path):
    """Resolve an explicitly selected control, then verify its actual executions.

    The claimed source alone grants nothing: _verify_control checks the exact
    archive location, eleven real Native runs, physical traces, frozen source,
    compiled C++/libraries and (for a new profile) every containment reader.
    """
    path=private(pointer_path).resolve(strict=True)
    need(path.name=='pointer.archive.json' and path.parent.parent==Path(data).resolve(strict=True)/'Seals' and
        re.fullmatch('native-group-control-[0-9a-f]{8}-analysis-01',path.parent.name),
        'main_group_pinned_control_pointer')
    pointer=load(path);folder=private(Path(data)/pointer['attempt_relative']).resolve(strict=True)
    need(folder.is_relative_to(Path(data).resolve(strict=True)/'Experiments'),'main_group_control_analysis_scope')
    control_root=load(folder/'result.json').get('source_commit')
    need(type(control_root) is str and re.fullmatch('[0-9a-f]{40}',control_root),
         'main_group_control_exact_source_required')
    return _verify_control(data, source, root_commit, seal, pointer_path, control_root_commit=control_root)


# When admitting a new compiled profile, the current verifier must also agree
# with the control's readers and Windows containment implementation. A report
# generated by arbitrary older or modified code cannot authorize new science.
CONTROL_READERS = [SCRIPTS+n for n in (
    'Analyze-Server15NativeGroupControl.py', 'Analyze-Server15LocalFeedbackM4Control.py',
    'Analyze-Server15CanonicalStudy.py', 'Run-Server15NativeGate.py',
    'native_group_admission.py', 'native_group_control_gate.py',
    'windows_group_reservation.py', 'windows_group_coordinator.py',
    'windows_owned_worker.py', 'main_group_admission.py', 'main_capacity.py',
    'Seal-Server15Attempt.py')]+['Scripts/StructTrain/TimeLearner/'+n for n in (
        'windows_process.py', 'native_gate.py', 'runtime.py')]


def _verify_control(data, source, root_commit, seal, pointer_path, *, control_root_commit):
    """Reverify real archives and compiled source; a supplied green JSON is insufficient."""
    need(type(control_root_commit) is str and re.fullmatch('[0-9a-f]{40}', control_root_commit),
         'main_group_control_exact_source_required')
    data = private(data).resolve(strict=True); source = private(source).resolve(strict=True)
    expected = data/'Seals'/('native-group-control-'+control_root_commit[:8]+'-analysis-01')/'pointer.archive.json'
    need(private(pointer_path).resolve(strict=True) == expected, 'main_group_pinned_control_pointer')

    def verified(path, role):
        with redirect_stdout(io.StringIO()):
            seal.verify(SimpleNamespace(data_root=data, archive_id=ARCHIVE, verify_pointer=path,
                maximum_bytes=64*GIB, maximum_files=1000000))
        p = load(path)
        need(p['status']['role'] == role and (p['status'].get('native_checks_passed') is True if role == 'native'
             else p['status'].get('analysis_complete') is True), 'main_group_control_parent_not_positive')
        folder = private(data/p['attempt_relative']).resolve(strict=True)
        need(folder.is_relative_to(data/'NativeChecks' if role == 'native' else data/'Experiments'),
             'main_group_control_parent_scope')
        return p, folder

    pointer, folder = verified(expected, 'analysis'); proof = load(folder/'result.json')
    control_summary(proof, control_root_commit=control_root_commit)
    execution_path = execution_parent_path(data,proof,control_root_commit=control_root_commit)
    execution_pointer, execution = verified(execution_path, 'analysis'); report = load(execution/'result.json')
    need(proof['execution_manifest_sha256'] == execution_pointer['manifest']['sha256'] and
         report['root_commit'] == control_root_commit and report['native_controls_complete'] is True and
         report['parallel_workers'] == 10 and len(report['cases']) == 11, 'main_group_control_execution_binding')
    need(set(report['cases']) == set(proof['native_process_intervals_filetime']), 'main_group_control_case_inventory')
    capture = load(execution/'group-capture.json')
    registry = private(capture['directory']).resolve(strict=True)
    need(registry.is_relative_to(data/'GroupWorkers'), 'main_group_control_registry_scope')
    files = {str(private(p).resolve(strict=True)):p for p in registry.rglob('*') if p.is_file()}
    need(set(files) == {r['path'] for r in capture['files']} and all(record(files[r['path']]) == r for r in capture['files']),
         'main_group_control_registry_changed')
    compiled = None; runtime = None; recipe = None
    for case, row in report['cases'].items():
        native_path = private(row['native_pointer']['path']).resolve(strict=True)
        analysis_path = private(row['analysis_pointer']['path']).resolve(strict=True)
        need(native_path.is_relative_to(data/'Seals') and analysis_path.is_relative_to(data/'Seals') and
             record(native_path) == row['native_pointer'] and record(analysis_path) == row['analysis_pointer'],
             'main_group_control_case_pointer_changed')
        native, gate = verified(native_path, 'native'); individual, audit = verified(analysis_path, 'analysis')
        need(native['status']['process_closure'] == 'bound_windows_job_closed' and
             native['manifest']['sha256'] == next(r for r in proof['trace_rows'] if r['case_id']==case)['native_manifest_sha256'] and
             load(audit/'result.json')['native_manifest_sha256'] == native['manifest']['sha256'],
             'main_group_control_case_closure_or_analysis_changed')
        rt = load(gate/'runtime.json')
        if compiled is None:
            compiled = private(rt['windows_source_root']).resolve(strict=True); runtime = rt
            recipe = load(gate/'source-protocol.json')
        need(rt['source_closure'] == runtime['source_closure'] and
             rt['source_closure']['root']['head'] == control_root_commit, 'main_group_control_mixed_compiled_source')
    need(compiled == Path(r'C:\Projects\nmsdk-axone-sdks')/control_root_commit[:8] and
         source_closure(compiled) == runtime['source_closure'] and
         proof['producer_sha256'] == sha(compiled/SCRIPTS/'Analyze-Server15NativeGroupControl.py'),
         'main_group_control_producer_or_frozen_sdk_changed')
    if control_root_commit != TEN_ROOT:
        declared = {r['workspace_path']:r for r in recipe['source_records']}
        for name in CONTROL_READERS:
            need(name in declared, 'main_group_control_reader_not_declared:'+name)
            raw = private(source/name).read_bytes().replace(b'\r\n', b'\n')
            previous = private(compiled/name).read_bytes().replace(b'\r\n', b'\n')
            ref = declared[name]
            need(raw == previous and len(raw) == ref['canonical_lf_bytes'] and
                 hashlib.sha256(raw).hexdigest() == ref['canonical_lf_sha256'],
                 'main_group_control_reader_changed:'+name)
    compared = []
    for r in recipe['source_records']:
        name = r['workspace_path']
        if name.endswith(('.cpp', '.h', '.inc')) or name.endswith('CMakeLists.txt'):
            raw = private(source/name).read_bytes().replace(b'\r\n', b'\n')
            need(len(raw) == r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == r['canonical_lf_sha256'],
                 'main_group_control_cpp_changed:'+name)
            compared.append(name)
    need('Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp' in compared,
         'main_group_control_missing_shared_native_implementation')
    trees = {}
    for module in ('Libraries/Nmsdk-PulseLib', 'Rdk'):
        previous = runtime['source_closure'][module]['head']
        current = _git(source/module, 'rev-parse', 'HEAD')
        trees[module] = _git(source/module, 'rev-parse', current+'^{tree}')
        need(trees[module] == _git(source/module, 'rev-parse', previous+'^{tree}'), 'main_group_control_library_changed')
    need(_git(source, 'rev-parse', 'HEAD') == root_commit, 'main_group_control_exact_current_sdk')
    return {'kind': 'axone_main_group_control_admission', 'schema_version': 1,
            'control_pointer': record(expected), 'control_manifest_sha256': pointer['manifest']['sha256'],
            'execution_pointer': record(execution_path), 'current_root_commit': root_commit,
            'control_root_commit': control_root_commit,
            'workers': 10, 'windows': 99, 'compiled_cpp_records_compared': len(compared),
            'production_library_trees': trees, 'models_executed_by_verifier': False}


def checked_record(row):
    need(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'} and type(row['bytes']) is int and
         0 < row['bytes'] <= 1024**2, 'main_group_binding_file_record')
    path = private(row['path']).resolve(strict=True)
    need(record(path) == row, 'main_group_binding_file_changed')
    return path


def condition_valid(recipe, config, selected, memory_bytes, wall_seconds):
    recipe_valid(recipe, selected); guarded_selection(recipe, config, selected)
    validate_limits(config['execution_limits'])
    need(config.get('group_resource_profile') == PROFILE and config.get('binding_version') == 3 and
         config['execution_limits']['maximum_memory_bytes'] == memory_bytes == GIB and
         config['execution_limits']['maximum_wall_seconds'] == wall_seconds,
         'main_group_explicit_resource_configuration_required')


def apply_resource_profile(config, control_admission):
    """Change only execution metadata; the caller must first verify real control."""
    value = deepcopy(config)
    validate_limits(value['execution_limits'])
    value['execution_limits']['maximum_memory_bytes'] = GIB
    value['execution_limits']['resource_rule'] += '-ten-worker-memory-v1'
    value.update(binding_version=3, group_resource_profile=PROFILE,
                 group_control_admission=deepcopy(control_admission))
    return value


def binding_valid(binding_path, spec, seal, *, expected_condition=None, expected_phase=None):
    binding_path = private(binding_path).resolve(strict=True); binding = load(binding_path)
    need(set(binding) == {'kind', 'schema_version', 'condition', 'primary_claim', 'capacity_ticket',
         'ten_control_pointer', 'canonical_phase_pointer'} and binding['kind'] == 'axone_main_group_slot_binding' and
         type(binding['schema_version']) is int and binding['schema_version'] == 1, 'main_group_binding_schema')
    source = private(spec['source_root']).resolve(strict=True); data = private(spec['data_root']).resolve(strict=True)
    config_path = checked_record(binding['condition'])
    need(config_path.is_relative_to(source) and (expected_condition is None or config_path == Path(expected_condition).resolve(strict=True)),
         'main_group_condition_path_disagrees')
    config = load(config_path); recipe = load(spec['protocol'])
    condition_valid(recipe, config, spec['test_id'], spec['memory_bytes'], spec['wall_seconds'])
    condition_path = private(source/config['source_condition_record']['workspace_path']).resolve(strict=True)
    need(condition_path.is_relative_to(source), 'main_group_source_condition_escape')
    raw = condition_path.read_bytes().replace(b'\r\n', b'\n'); ref = config['source_condition_record']
    need(len(raw) == ref['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == ref['canonical_lf_sha256'],
         'main_group_scientific_condition_changed')
    condition = load(condition_path); attempt = Path(spec['output']).name
    need(condition['id'] == config['id'] and condition['method'] == 'axone', 'main_group_condition_identity')
    claim = checked_record(binding['primary_claim'])
    need(claim == claims.existing(CONTROL/'main-training-primary-claims-v1', condition,
         config['receiver_reference']['archive_sha256'], attempt) and
         load(claim)['root_commit_at_dispatch'] == spec['source_root_commit'], 'main_group_primary_claim_disagrees')
    ticket_path = checked_record(binding['capacity_ticket'])
    need(ticket_path.is_relative_to(data/'Reservations/MainDisk'), 'main_group_capacity_ticket_scope')
    pool = DiskCapacity(config['capacity_policy']['registry_directory'])
    pool.admit(ticket_path, case_id=config['id'], root_commit=spec['source_root_commit'], storage_id=ARCHIVE,
               minimum_bytes=config['execution_limits']['maximum_primary_bytes']+GIB)
    phase = binding['canonical_phase_pointer']
    need((condition['initial_state']['seed_index'] is None) == (phase is None), 'main_group_phase_scope')
    if phase is not None:
        phase = checked_record(phase)
        need(expected_phase is None or phase == Path(expected_phase).resolve(strict=True), 'main_group_phase_pointer_disagrees')
    else:need(expected_phase is None, 'main_group_canonical_case_cannot_borrow_phase')
    from .main_canonical_phase import require_phase
    require_phase(source, spec['source_root_commit'], data, config['id'], phase, seal)
    control = checked_record(binding['ten_control_pointer'])
    need(binding['ten_control_pointer'] == config['group_control_admission']['control_pointer'],
         'main_group_bound_control_pointer_disagrees')
    admitted = verify_control(data, source, spec['source_root_commit'], seal, control)
    return admitted, binding


def prepare_tickets(reservation, manifest, specifications, bindings, seal):
    need(len(manifest['workers']) == 10 and set(bindings) == set(specifications), 'main_group_exact_ten_conditions')
    common.specifications_valid(specifications, manifest, _recipe_validator=recipe_valid)
    directory = reservation.directory/'groups'/manifest['group_id']; extra = {}
    for i, worker in enumerate(manifest['workers']):
        case = worker['case_id']; path = directory/('scientific-binding-'+str(i)+'.json')
        write(path, bindings[case]); binding_valid(path, specifications[case], seal)
        extra[case] = {'scientific_binding': record(path)}
    return common._prepare_tickets(reservation, manifest, specifications, scope=SCOPE, schema_version=2,
                                  recipe_validator=recipe_valid, extra=extra)


def admit(path, *, main_condition, canonical_phase=None, **args):
    # The real native gate supplies this archive adapter from its frozen SDK.
    from .main_evaluation_lineage import load as module
    source = Path(args['source_root']).resolve(strict=True)
    seal = module('main_group_admission_archive', source/SCRIPTS/'Seal-Server15Attempt.py')
    captured = {}
    def check(ticket, recipe):
        spec = dict(source_root=args['source_root'], source_root_commit=args['source_root_commit'],
            data_root=args['data_root'], protocol=args['protocol'], test_id=args['selected_test_id'],
            output=args['output'], memory_bytes=args['memory_bytes'], wall_seconds=args['wall_seconds'])
        binding_path = checked_record(ticket['scientific_binding'])
        directory = Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent == directory and len(load(directory/'manifest.json')['workers']) == 10,
             'main_group_binding_outside_ten_worker_group')
        need((load(binding_path)['canonical_phase_pointer'] is None) == (canonical_phase is None),
             'main_group_native_phase_argument_disagrees')
        captured['control'], captured['binding'] = binding_valid(binding_path, spec, seal,
            expected_condition=main_condition, expected_phase=canonical_phase)
        captured['path'] = binding_path
    value = common._admit(path, **args, scope=SCOPE, schema_version=2, binding_validator=check)
    value.update(scientific_condition_admitted=True, scientific_execution_authorized=True,
                 training_attested=False, control_admission=captured['control'])
    # The configuration already declares this exact control pointer as a DATA
    # input; do not introduce a second role for the same Windows path.
    value['external_data_inputs'] += [{'name': 'main_group_scientific_binding', **record(captured['path'])}]
    return value
