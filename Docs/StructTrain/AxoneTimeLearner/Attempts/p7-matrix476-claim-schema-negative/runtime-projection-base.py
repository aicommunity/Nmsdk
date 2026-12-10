"""Preserve P7 science while adding explicitly bounded engineering resources.

Pure projection is not Native admission. The .15 CLI requires real sealed P6
parents and an existing quantity-capacity registry, and never runs a model.
"""
from copy import deepcopy
import argparse
import json
import os
from pathlib import Path, PureWindowsPath
import re
import socket
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind_robustness_batches as b
from main_capacity import DiskCapacity, record as file_record
from main_execution_budget import validate_limits

PROFILE = 'P7-serial-engineering-upper-budgets-v1'
PROTOCOLS = b.BASE+'window-native-v1/contracts/'
GIB = 1024**3
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
META = frozenset(('archive_id', 'execution_limits', 'capacity_policy', 'external_data_inputs',
                 'resource_profile', 'source_condition_record', 'binding_source_root_commit',
                 'binding_source_bin_commit'))


def need(value, reason):
    if not value:
        raise ValueError('P7_resource_'+reason)


def limits():
    # These are prospective stop ceilings, not a measured cost or group grant.
    return {'maximum_wall_seconds': 86400, 'maximum_memory_bytes': GIB,
            'maximum_primary_bytes': 8*GIB, 'maximum_log_bytes': 64*1024**2,
            'minimum_free_bytes': 64*GIB, 'guard_poll_seconds': 1.,
            'resource_rule': PROFILE, 'forecast_is_measurement_of_current_condition': False,
            'primary_limit_semantics': 'sampled_stop_threshold_not_atomic_byte_ceiling'}


def original_condition(value):
    return {key: deepcopy(item) for key, item in value.items() if key not in META}


def scientific_record(value):
    name = b.OUTPUT+'bound-conditions/'+value['id']+'.json'
    return b.record(name, b.encode(original_condition(value)))


def configuration_valid(value):
    need(value.get('resource_profile') == PROFILE and value.get('execution_limits') == limits(), 'explicit_bootstrap_ceilings')
    validate_limits(value['execution_limits'])
    need(type(value.get('samples')) is int and 0 < value['samples'] <= 600000 and
         type(value.get('root_windows')) is int and 0 < value['root_windows'] <= value['samples'], 'whole_batch_budget')
    for key in ('binding_source_root_commit', 'binding_source_bin_commit'):
        need(type(value.get(key)) is str and re.fullmatch('[0-9a-f]{40}', value[key]), 'source_commit')
    need(value.get('source_condition_record') == scientific_record(value), 'unchanged_scientific_configuration')
    policy = value['capacity_policy']
    registry = PureWindowsPath(policy['registry_directory'])
    need(registry.is_relative_to(PureWindowsPath(r'C:\Projects\nmsdk-axone-control')) and
         '..' not in registry.parts and type(policy['capability_record']['bytes']) is int and
         0 < policy['capability_record']['bytes'] <= 1024**2 and
         re.fullmatch('[0-9a-f]{64}', policy['capability_record']['sha256']), 'quantity_registry_declaration')
    rows = value.get('external_data_inputs')
    expected = {'archive_marker': PureWindowsPath(b.DATA)/'archive.root.json',
                'P7_capacity_policy': registry/'capability.json'}
    need(type(rows) is list and len(rows) == 2 and {row['name'] for row in rows} == set(expected), 'base_external_inputs')
    for row in rows:
        need(PureWindowsPath(row['path']) == expected[row['name']] and type(row['bytes']) is int and
             0 < row['bytes'] <= 1024**2 and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'external_input_record')
    capability = next(row for row in rows if row['name'] == 'P7_capacity_policy')
    need({key: capability[key] for key in ('bytes', 'sha256')} == policy['capability_record'], 'external_capability_binding')


def compose(original, root_commit, bin_commit, policy, external_inputs):
    need(not (set(original) & META) and original.get('kind') == 'axone_robustness_window_batch_configuration'
         and original.get('runtime_execution_allowed') is True, 'unmodified_bound_condition_required')
    value = deepcopy(original)
    value.update(archive_id=b.h.ARCHIVE, execution_limits=limits(), capacity_policy=deepcopy(policy),
                 external_data_inputs=deepcopy(external_inputs), resource_profile=PROFILE,
                 source_condition_record=b.record(b.OUTPUT+'bound-conditions/'+original['id']+'.json', b.encode(original)),
                 binding_source_root_commit=root_commit, binding_source_bin_commit=bin_commit)
    configuration_valid(value)
    return value


def projection_files(bound_files, scientific_load, shared_records, root_commit, bin_commit, policy, external_inputs):
    """Project all 310 parents or the explicitly separate one-parent scope."""
    import robustness_native_contract as native
    files = dict(bound_files)
    index, shards, _ = native.selectors(files.__getitem__)
    need(len(files) == (17118 if index['scope'] == b.FULL else 58), 'complete_original_binding_files')

    def put(name, value):
        raw = b.encode(value)
        need(len(raw) <= 1024**2, 'published_file_size')
        files[name] = raw
        return b.record(name, raw)

    for shard in shards:
        for task in shard['tasks']:
            ref = task['record'];raw = files[ref['workspace_path']]
            need(b.record(ref['workspace_path'], raw) == ref, 'bound_condition_bytes')
            original = json.loads(raw)
            need(raw == b.encode(original), 'canonical_original_condition')
            projected = compose(original, root_commit, bin_commit, policy, external_inputs)
            source_ref = projected['source_condition_record']
            need(source_ref['workspace_path'] not in files, 'source_copy_collision')
            files[source_ref['workspace_path']] = raw
            task['record'] = put(ref['workspace_path'], projected)
    for ref, shard in zip(index['shards'], shards):
        ref.update(put(ref['workspace_path'], shard))
    index.update(resource_profile=PROFILE, native_resource_admission_complete=False)
    put(b.OUTPUT+'index.json', index)
    manifest = json.loads(files[b.OUTPUT+'manifest.json'])
    manifest.update(index_record=b.record(b.OUTPUT+'index.json', files[b.OUTPUT+'index.json']),
                    resource_profile=PROFILE, source_condition_copies=index['task_count'],
                    native_resource_admission_complete=False, scientific_matrix_complete=False,
                    resource_profile_is_measurement=False)
    put(b.OUTPUT+'manifest.json', manifest)

    def load(name):
        return files[name] if name in files else scientific_load(name)

    selection = native.selectors(load)
    for number in range(len(selection[1])):
        value = native.recipe(load, shared_records, number, selection)
        native.declared_tests(value)
        put(PROTOCOLS+f'shard{number:03d}.json', value)
    need(len(files) == len(bound_files)+index['task_count']+len(shards), 'all_source_copies_and_protocols')
    from robustness_group_plan import declaration_files as group_declarations
    files.update(group_declarations(load, selection))
    from robustness_window_control import declaration_files as control_declarations
    files.update(control_declarations(load, selection))
    return files


def source_condition(source, value):
    configuration_valid(value)
    ref = value['source_condition_record']
    raw = b.h.member(source, ref['workspace_path']).read_bytes()
    need(b.record(ref['workspace_path'], raw) == ref and raw == b.encode(original_condition(value)), 'scientific_source_copy_changed')
    return json.loads(raw)


def source_provenance(source, value):
    root_commit, bin_commit = [value[key] for key in ('binding_source_root_commit', 'binding_source_bin_commit')]
    need(all(type(head) is str and re.fullmatch('[0-9a-f]{40}', head) for head in (root_commit, bin_commit)), 'source_commit')
    def git(folder, *arguments):
        result = subprocess.run([GIT, '-C', str(folder), *arguments], capture_output=True, timeout=30)
        need(result.returncode == 0, 'source_git_provenance')
        return result.stdout.decode().strip()
    link = git(source, 'ls-tree', root_commit, 'Bin').split()
    need(len(link) == 4 and link[:2] == ['160000', 'commit'] and link[2] == bin_commit, 'source_bin_gitlink')
    git(source, 'merge-base', '--is-ancestor', root_commit, 'HEAD')
    git(source/'Bin', 'merge-base', '--is-ancestor', bin_commit, 'HEAD')
    return {'binding_source_root_commit': root_commit, 'binding_source_bin_commit': bin_commit,
            'execution_root_commit': git(source, 'rev-parse', 'HEAD'),
            'execution_bin_commit': git(source/'Bin', 'rev-parse', 'HEAD'),
            'original_gitlink_and_ancestry_verified': True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'data-root', 'request', 'capacity-directory', 'archive-adapter', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--archive-adapter-sha256', required=True)
    args = p.parse_args();sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    need(b.h.sha(args.archive_adapter.read_bytes()) == args.archive_adapter_sha256, 'archive_adapter_bytes')
    seal = b.h.load('P7_resource_sealer', args.archive_adapter)
    data, marker, _ = seal.root_identity(args.data_root, b.h.ARCHIVE)
    need(str(data) == b.DATA, 'authoritative_data_root')
    source = args.source_root.resolve(strict=True);output = args.output.resolve()
    need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
         b.h.member(source, b.h.SCRIPTS+'robustness_runtime_projection.py').read_bytes() == Path(__file__).read_bytes(), 'published_source')
    need(not output.exists() and output.is_relative_to(Path(r'C:\Projects')) and not output.is_relative_to(source)
         and not source.is_relative_to(output), 'fresh_separate_projection')
    os.environ['PATH'] = str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure = source_closure(source)
    def head(folder):
        return subprocess.run([GIT, '-C', str(folder), 'rev-parse', 'HEAD'], check=True, capture_output=True, timeout=30).stdout.decode().strip()
    root_commit, bin_commit = head(source), head(source/'Bin')
    request_raw = args.request.read_bytes();request = json.loads(request_raw)
    need(request.get('kind') == 'axone_robustness_parent_binding_request' and type(request.get('schema_version')) is int
         and request['schema_version'] == 1 and request.get('scope') in (b.FULL, b.ENGINEERING)
         and type(request.get('parents')) is list, 'request_schema')
    capacity_directory = args.capacity_directory.resolve(strict=True)
    need(capacity_directory.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and
         (capacity_directory/'capacity.sqlite3').is_file(), 'existing_owned_capacity_registry')
    pool = DiskCapacity(capacity_directory)
    need(pool.directory.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and
         Path(pool.capability['disk_root']).resolve(strict=True) == data and
         pool.capability['storage_id'] == b.h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
         pool.capability['capacity_bytes'] >= limits()['maximum_primary_bytes']+GIB, 'real_quantity_capacity')
    policy = {'registry_directory': str(pool.directory), 'capability_record': file_record(pool.directory/'capability.json')}
    external = [{'name': name, 'path': str(path), **file_record(path)} for name, path in
                (('archive_marker', data/'archive.root.json'), ('P7_capacity_policy', pool.directory/'capability.json'))]
    inputs = b.source_inputs(source)
    reader = b.h.load('P7_resource_parent_reader', source/(b.h.SCRIPTS+'Analyze-Server15RobustnessBatch.py'))
    codec = b.h.load('P7_resource_codec', source/(b.h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    import bound_p7_authoring as authoring
    parents, bound, catalogue_gate = authoring.bind_request(data, request, inputs, seal, codec, reader)
    import robustness_native_contract as native
    shared = [native.canonical_record(name, b.h.member(source, name).read_bytes()) for name in native.OWN]
    files = projection_files(bound, lambda name: b.h.member(source, name).read_bytes(), shared,
                             root_commit, bin_commit, policy, external)
    need(inputs == b.source_inputs(source) and request_raw == args.request.read_bytes() and
         policy['capability_record'] == file_record(pool.directory/'capability.json') and source_closure(source) == closure, 'source_or_registry_changed')
    for item, parent in zip(request['parents'], parents):
        need(b.resolve_parent(data, item, inputs, seal, codec, reader) == parent, 'parent_changed_during_projection')
    authoring.unchanged(catalogue_gate)
    need(inputs == b.source_inputs(source) and request_raw == args.request.read_bytes() and
         policy['capability_record'] == file_record(pool.directory/'capability.json') and source_closure(source) == closure,
         'source_or_registry_changed_after_full_parent_recheck')
    output.mkdir()
    for name, raw in files.items():
        path = output/name;path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
        need(path.read_bytes() == raw, 'projection_readback')
    result = {'kind': 'axone_robustness_resource_projection', 'schema_version': 1, 'source_root_commit': root_commit,
              'scope': request['scope'], 'parents': len(parents), 'configuration_files': len(files),
              'resource_profile': PROFILE, 'models_executed': False, 'training_performed': False,
              'quantity_reservations_created': False, 'native_or_parallel_admission_complete': False}
    (output/'binding-result.json').write_bytes(b.encode(result));print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
