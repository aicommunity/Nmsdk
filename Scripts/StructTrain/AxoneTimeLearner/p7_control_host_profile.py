"""Explicit host-resource adapters for the frozen full P7 1+10 algorithms.

No frozen SDK file is changed. The actual adapter entry is recorded separately
from the base algorithm. This module alone never authorizes a scientific run.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

GIB = 1024**3
ROOT = '4683d09e347a2fcbfe3e8cdf60458204e24365ba'
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
SCRIPTS = SDK/'Scripts/StructTrain/AxoneTimeLearner'
OWN = Path(r'C:\Projects\nmsdk-axone-control\p7-host-control455-source-01')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ENTRIES = {'controller': 'run-p7-host-control455.py',
           'aggregate': 'aggregate-p7-host-control455.py',
           'reader': 'read-p7-host-control455.py'}
BASE = {
    'controller': ('run_robustness_control_controller.py', 'e8301f898ed6eb6c5bcf19e1638f887051e32d92'),
    'aggregate': ('run_robustness_control_aggregate.py', '402ad60fbd946eea1c7bb8536fa46bb80908c001'),
    'reader': ('robustness_control_aggregate.py', '63486180c37d24279e555d1929263551d44c6a06'),
    'admission': ('robustness_group_admission.py', 'cae54c83813aaa8eebce0cb4a372fc5d3c2d9994'),
}
PROFILE = {
    'kind': 'axone_P7_explicit_host_resource_profile', 'schema_version': 1,
    'profile_id': 'P7-host23-group22p5-free2-v1',
    'execution_root': ROOT, 'serial_native_cases': 1, 'parallel_native_cases': 10,
    'native_memory_bytes': GIB, 'slot_memory_bytes': 2*GIB,
    'coordinator_memory_bytes': GIB//2, 'group_memory_capacity_bytes': 21*GIB,
    'group_reserved_memory_bytes': 20*GIB+GIB//2,
    'minimum_free_memory_bytes': 2*GIB,
    'outer_allowance_bytes': GIB//2, 'minimum_host_available_bytes': 23*GIB,
    'controller_memory_bytes': 22*GIB, 'child_memory_bytes': 24*GIB,
    'outer_memory_bytes': 26*GIB, 'maximum_processes': 64,
    'minimum_free_disk_bytes': 64*GIB,
    'host_memory_monitor_semantics': 'polled_available_physical_not_atomic',
    'automatic_native_retry_allowed': False, 'scientific_P7_admitted': False,
}


def need(condition, reason):
    if not condition:
        raise ValueError('P7_host_profile_'+reason)


def canonical(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 1024**2, 'source_size')
    return raw.replace(b'\r\n', b'\n')


def checked_base(role, raw):
    need(role in BASE, 'base_role')
    raw = canonical(raw)
    blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    need(blob == BASE[role][1], 'frozen_algorithm_changed')
    return raw


def transformed(role, raw):
    """Only a group reserve constant and two actual child entry paths vary."""
    tree = ast.parse(checked_base(role, raw));changes = []
    if role == 'controller':
        worker = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'worker')
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        for node in ast.walk(worker):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == 'GroupReservation.create':
                kw = next(k for k in node.keywords if k.arg == 'minimum_free_memory_bytes')
                need(ast.unparse(kw.value) == '4 * GIB', 'base_group_floor')
                kw.value = ast.parse('2*GIB', mode='eval').body
                changes.append('group_free_floor_4_to_2_GiB')
        for node in ast.walk(run):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == 'OwnedWorker':
                kw = next(k for k in node.keywords if k.arg == 'entry')
                need(ast.unparse(kw.value) == 'Path(__file__)', 'base_controller_entry')
                kw.value = ast.parse('Path(PROFILE_CONTROLLER_ENTRY)', mode='eval').body
                changes.append('owned_controller_entry_is_actual_adapter')
        need(changes == ['group_free_floor_4_to_2_GiB', 'owned_controller_entry_is_actual_adapter'],
             'exact_controller_delta')
    elif role == 'aggregate':
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        for node in ast.walk(run):
            if isinstance(node, ast.Assign) and [ast.unparse(t) for t in node.targets] == ['entry']:
                need(ast.unparse(node.value) == "source / c.b.h.SCRIPTS / 'Analyze-Server15RobustnessControlAggregate.py'",
                     'base_reader_entry')
                node.value = ast.parse('Path(PROFILE_READER_ENTRY)', mode='eval').body
                changes.append('owned_reader_entry_is_actual_adapter')
        need(changes == ['owned_reader_entry_is_actual_adapter'], 'exact_aggregate_delta')
    else:
        need(role in ('reader', 'admission'), 'unmodified_reader_role')
    tree = ast.fix_missing_locations(tree)
    return tree, changes


def record(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and
         0 <= path.stat().st_size <= 1024**2, 'small_regular_source')
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def small_json(path):
    record(path)
    def pairs(rows):
        value = {}
        for key, item in rows:
            need(key not in value, 'duplicate_json_key');value[key] = item
        return value
    def invalid(value):
        raise ValueError('P7_host_profile_nonfinite_json')
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid)


def git_blob(repository, commit, workspace):
    need(type(commit) is str and len(commit) == 40 and all(c in '0123456789abcdef' for c in commit), 'source_commit')
    result = subprocess.run([str(GIT), '-C', str(repository), 'show', commit+':'+workspace],
                            capture_output=True, check=True, timeout=60, creationflags=0x08000000)
    need(0 < len(result.stdout) <= 1024**2, 'git_source_bound')
    return result.stdout


def packet_binding():
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    need(Path(__file__).resolve(strict=True) == OWN/'p7_control_host_profile.py', 'actual_profile_location')
    own = small_json(OWN/'source.json')
    need(own['kind'] == 'axone_P7_host_resource_profile_source' and own['schema_version'] == 1,
         'source_descriptor')
    expected_names = {'p7_control_host_profile.py', 'test_p7_control_host_profile.py', *ENTRIES.values()}
    need(len(own['files']) == len(expected_names) and {r['name'] for r in own['files']} == expected_names,
         'exact_source_roster')
    records = {}
    for row in own['files']:
        path = OWN/row['name'];actual = record(path)
        need(actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256'] and
             path.read_bytes() == git_blob(CACHE, own['root_commit'], row['workspace_path']), 'actual_source_bytes')
        records[row['name']] = actual
    policy_path = OWN/'protocol.json';policy = small_json(policy_path)
    need(policy_path.read_bytes() == git_blob(CACHE/'Bin', own['bin_commit'], own['policy_workspace_path']) and
         policy['resource_profile'] == PROFILE and policy['runtime_execution_allowed'] is False,
         'published_profile_policy')
    return dict(kind='axone_P7_actual_host_profile_binding', schema_version=1,
                resource_profile=copy.deepcopy(PROFILE), root_commit=own['root_commit'], bin_commit=own['bin_commit'],
                policy_record=record(policy_path), source_descriptor=record(OWN/'source.json'),
                actual_source_records=records, base_algorithm_blobs={k:list(v) for k,v in BASE.items()},
                frozen_sdk_unchanged=True, automatic_native_retry_allowed=False,
                standalone_runtime_authorization=False, scientific_P7_admitted=False)


def resources_available(available, *, active_compute=False):
    need(type(available) is int and available >= 0 and type(active_compute) is bool, 'host_observation')
    return not active_compute and available >= PROFILE['minimum_host_available_bytes']


def memory_stop_reason(available):
    need(type(available) is int and available >= 0, 'memory_observation')
    return 'host_available_physical_below_2GiB' if available < PROFILE['minimum_free_memory_bytes'] else None


def actual_owned_entry(entry, memory, processes, wall):
    """Only the two declared actor roles can replace the original entry."""
    entry = Path(entry)
    if entry == SCRIPTS/BASE['controller'][0]:
        need((memory, processes, wall) == (22*GIB, 64, 216000), 'controller_limits')
        return OWN/ENTRIES['controller']
    if entry == SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py':
        need((memory, processes, wall) == (2*GIB, 8, 3600), 'reader_limits')
        return OWN/ENTRIES['reader']
    return entry


def check_group_capability(capability, manifest):
    expected = dict(memory_capacity_bytes=21*GIB, coordinator_memory_bytes=GIB//2,
                    minimum_free_memory_bytes=2*GIB, minimum_free_disk_bytes=64*GIB, maximum_workers=10)
    need(all(type(capability.get(k)) is int and capability[k] == v for k, v in expected.items()),
         'actual_group_capability')
    need(len(manifest['workers']) == 10 and
         manifest['reserved_memory_bytes'] == PROFILE['group_reserved_memory_bytes'] and
         manifest['available_memory_bytes_before'] >= PROFILE['group_reserved_memory_bytes']+2*GIB and
         all(w['memory_bytes'] == 2*GIB and w['maximum_processes'] == 16 and
             w['maximum_wall_seconds'] == 86700 for w in manifest['workers']), 'actual_group_reservation')


def load_base(role, name):
    """__file__ identifies the unchanged base, not the actual entry actor.

    Owned requests always use the new entry. The sealed profile binding names
    both roles; the base's source checks therefore retain their original scope.
    """
    path = SCRIPTS/BASE[role][0];tree, changes = transformed(role, path.read_bytes())
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module
    module.PROFILE_CONTROLLER_ENTRY = str(OWN/ENTRIES['controller'])
    module.PROFILE_READER_ENTRY = str(OWN/ENTRIES['reader'])
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    module.__axone_host_profile__ = dict(base_file=str(path), actual_adapter_directory=str(OWN),
                                        ast_changes=changes, frozen_base_file_modified=False)
    return module


def reader_module(binding):
    reader = load_base('reader', 'robustness_control_aggregate')
    original_owned, original_group, original_read = reader.owned, reader.group_capture, reader.readback
    def owned(folder, entry, memory, processes, wall, original_folder=None):
        return original_owned(folder, actual_owned_entry(entry, memory, processes, wall),
                              memory, processes, wall, original_folder)
    def group_capture(execution, report, source):
        manifest, directory, mapping = original_group(execution, report, source)
        original = Path(reader.c.b.h.read(execution/'group-capture.json')['directory'])
        need(str(original/'capability.json') in mapping, 'retained_capability_missing')
        check_group_capability(reader.c.b.h.read(mapping[str(original/'capability.json')]), manifest)
        return manifest, directory, mapping
    def readback(data, pointer, seal, *, archive_only=False):
        result = original_read(data, pointer, seal, archive_only=archive_only)
        archived = reader.c.b.h.verified_pointer(data, pointer, seal, False)
        execution = reader.c.b.h.member(data, archived['attempt_relative'])
        need(small_json(execution/'host-resource-profile.json') == binding, 'sealed_actual_adapter_binding')
        result['base_producer_sha256'] = result['producer_sha256']
        result['producer_sha256'] = record(OWN/ENTRIES['reader'])['sha256']
        result['host_resource_profile'] = copy.deepcopy(binding)
        need(packet_binding() == binding, 'adapter_changed_during_read')
        return result
    reader.owned, reader.group_capture, reader.readback = owned, group_capture, readback
    return reader


def admission_module(binding):
    """Fresh full verification for a future explicitly configured matrix actor."""
    reader_module(binding)
    module = load_base('admission', 'P7_explicit_host_profile_admission')
    need(module.aggregate is sys.modules['robustness_control_aggregate'], 'actual_resource_reader_not_installed')
    return module


def main(role):
    need(role in ENTRIES and Path(sys.argv[0]).resolve(strict=True) == OWN/ENTRIES[role], 'actual_entry_role')
    sys.dont_write_bytecode = True
    os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    binding = packet_binding()
    need(binding['standalone_runtime_authorization'] is True, 'operational_admission_not_installed')
    sys.path[:0] = [str(OWN), str(SDK), str(SCRIPTS)]
    if role == 'controller':
        module = load_base(role, 'P7_explicit_host_profile_controller')
        stop, seal_attempt = module.stop_reason, module.seal_attempt
        def guarded_stop(*args, **kwargs):
            from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
            return stop(*args, **kwargs) or memory_stop_reason(memory()['available_physical_bytes'])
        def sealed_profile(seal, data, output, kind):
            need(packet_binding() == binding, 'adapter_changed_before_seal')
            with (output/'host-resource-profile.json').open('xb') as stream:
                stream.write((json.dumps(binding, sort_keys=True, indent=2)+'\n').encode())
            return seal_attempt(seal, data, output, kind)
        module.stop_reason, module.seal_attempt = guarded_stop, sealed_profile
    elif role == 'reader':
        module = reader_module(binding)
    else:
        reader_module(binding)
        module = load_base(role, 'P7_explicit_host_profile_aggregate_owner')
        need(module.reader is sys.modules['robustness_control_aggregate'], 'actual_aggregate_reader_not_installed')
    return module.main()
