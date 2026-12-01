"""Bind the fifty P5 declarations to real closed cold-construction evidence."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
SOURCE = BASE+'/P5/all-spans-local-m4-source-v1'
OUTPUT = BASE+'/P5/all-spans-local-m4-runtime-v1'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
SPANS = (25, 50, 100, 200, 480)
OLD_PROTOCOL = BASE+'/protocols/P5-local-m4-training-v7.json'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
OWN = [SCRIPTS+n for n in ('generate_all_span_local_m4_runtime.py', 'Prepare-Server15AllSpanRuntime.py',
    'Validate-Server15AllSpanLocalM4.ps1', 'Launch-Server15AllSpanLocalM4.ps1', 'run_all_span_local_gate.py', 'Analyze-Server15ColdFeedback.py',
    'Analyze-Server15LocalM4Study.py', 'Analyze-Server15AllSpanLocalM4.py', 'generate_all_span_local_m4_source.py',
    'Run-Server15NativeGate.py', 'Seal-Server15Attempt.py', 'Snapshot-Server15FeedbackObserver.py',
    'main_capacity.py', 'main_execution_budget.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/AllSpansLocalM4Protocol.ru.md',
        'Scripts/StructTrain/TimeLearner/native_gate_inputs.py']


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def record(path):
    raw = path.read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def sources(root):
    names = {r['workspace_path'] for r in read(root/OLD_PROTOCOL)['source_records']} | set(OWN) | {OLD_PROTOCOL, SOURCE+'/manifest.json'}
    names.update(row['workspace_path'] for row in read(root/(SOURCE+'/manifest.json'))['conditions'])
    for span in SPANS:
        names.update(BASE+name for name in (f'/P6/main-inputs-v1/span{span}_f20000.json',
            f'/P6/common-inputs-v1/span{span}_f20000.json', f'/P2/historical-patterns/span{span}ms.json'))
    return sorted(names)


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                       capture_output=True, env=env)
    need(p.returncode == 0, p.stderr.decode('utf-8', errors='replace')[-3000:])
    return p.stdout.decode().strip()


def limits(training):
    return {'maximum_wall_seconds': 86400 if training else 600, 'maximum_memory_bytes': 4*1024**3,
            'maximum_primary_bytes': (2*1024**3 if training else 128*1024**2),
            'maximum_log_bytes': 128*1024**2, 'minimum_free_bytes': 32*1024**3,
            'guard_poll_seconds': 1.0, 'primary_limit_semantics': 'sampled_stop_threshold_not_atomic_byte_ceiling'}


def generate(a):
    need(socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    need(re.fullmatch('[0-9a-f]{40}', a.root_commit) is not None, 'all_spans_binding_source_commit')
    os.environ['PATH'] = str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    root = a.source_root.resolve(strict=True); data = a.data_root.resolve(strict=True)
    output = a.output_root.resolve(); need(not output.exists(), 'fresh_all_spans_runtime_output_required')
    for path, expected in ((a.archive_adapter, a.archive_adapter_sha256), (a.gate_helper, a.gate_helper_sha256)):
        need(record(path)['sha256'] == expected, 'all_spans_binding_dependency_changed')
    adapter = load(a.archive_adapter, 'all_spans_archive'); helper = load(a.gate_helper, 'all_spans_gate')
    actual_data, marker, _ = adapter.root_identity(data, a.archive_id)
    need(actual_data == data and marker['volume_serial'] == 'CC129017', 'all_spans_wrong_storage')
    native, cold_protocol, cold_pointer = helper.native_gate(data, a.cold_native_pointer, 11, adapter, a)
    need(cold_protocol['kind'] == 'axone_local_m4_initialization_contract' and
         cold_protocol['protocol_id'] in ('P5-local-m4-initialization-v3', 'P5-local-m4-initialization-v4') and
         cold_protocol['model_calculate_called_by_tests'] is False, 'all_spans_real_cold_eleven_required')
    adapter.verify(argparse.Namespace(data_root=data, archive_id=a.archive_id, verify_pointer=a.cold_analysis_pointer,
        maximum_bytes=8*1024**3, maximum_files=20000))
    pointer = read(a.cold_analysis_pointer); cold = read(data/pointer['attempt_relative']/'result.json')
    need(pointer['status']['role'] == 'analysis' and pointer['status']['analysis_complete'] is True and
         cold['kind'] == 'axone_local_m4_initialization_analysis' and cold['analysis_complete'] is True and
         cold['native_cases'] == 11 and cold['native_pointer_sha256'] == record(a.cold_native_pointer)['sha256'] and
         cold['native_manifest_sha256'] == cold_pointer['manifest']['sha256'], 'all_spans_cold_audit_not_bound_to_native')
    cold_runtime = read(native/'runtime.json'); cold_sdk = Path(cold_runtime['windows_source_root']).resolve(strict=True)
    sys.path.insert(0, str(cold_sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(cold_sdk) == cold_runtime['source_closure'], 'all_spans_parent_cold_sdk_changed')
    component_trees = {}
    for prefix in ('Libraries/Nmsdk-PulseLib', 'Rdk'):
        head = git(a.git_root, 'ls-tree', a.root_commit, prefix).split()[2]
        current_tree = git(a.git_root/prefix, 'rev-parse', head+'^{tree}')
        need(git(cold_sdk/prefix, 'rev-parse', 'HEAD^{tree}') == current_tree, 'all_spans_components_changed_since_cold_validation')
        component_trees[prefix] = current_tree
    sys.path.insert(0, str(root/'Scripts/StructTrain/AxoneTimeLearner'))
    from main_capacity import DiskCapacity
    pool = DiskCapacity(a.capacity_directory)
    need(Path(pool.capability['disk_root']).resolve(strict=True) == data and
         pool.capability['storage_id'] == a.archive_id and pool.capability['volume_serial'] == marker['volume_serial'],
         'all_spans_capacity_pool_wrong_storage')
    with pool.transaction() as db:
        quantities = pool.quantities(db)
    need(quantities['capacity_bytes']-quantities['reserved_bytes']-quantities['committed_bytes'] >= 4*1024**3,
         'all_spans_capacity_has_no_room_for_one_training_batch')
    policy = {'registry_directory': str(pool.directory), 'capability_record': record(pool.directory/'capability.json')}
    manifest = read(root/(SOURCE+'/manifest.json')); rows = manifest['conditions']
    need(manifest['runtime_execution_allowed'] is False and len(rows) == len({r['id'] for r in rows}) == 50,
         'all_spans_fifty_source_conditions_required')
    reference = {'analysis_pointer_archive_relative': a.cold_analysis_pointer.relative_to(data).as_posix(),
                 'analysis_pointer_sha256': record(a.cold_analysis_pointer)['sha256'],
                 'native_pointer_archive_relative': a.cold_native_pointer.relative_to(data).as_posix(),
                 'native_pointer_sha256': record(a.cold_native_pointer)['sha256'],
                 'native_manifest_sha256': cold_pointer['manifest']['sha256'], 'component_trees': component_trees}
    files = {}; configs = []; by_span = {s: [] for s in SPANS}; archive = None

    def write(name, value):
        raw = encoded(value); need(len(raw) <= 1024**2, 'all_spans_git_file_size_limit')
        need(encoded(json.loads(raw)) == raw and name not in files, 'all_spans_serialization_or_duplicate')
        files[name] = raw
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)

    for row in rows:
        path = root/row['workspace_path']; original = read(path); measured = record(path)
        need(measured == {k: row[k] for k in ('bytes', 'sha256')} and original['id'] == row['id'] and
             original['span_ms'] == row['span_ms'] and original['runtime_execution_allowed'] is False,
             'all_spans_source_config_changed')
        span = original['span_ms']; need(span in SPANS, 'all_spans_unknown_duration')
        corpus = read(root/(BASE+f'/P6/main-inputs-v1/span{span}_f20000.json'))
        need(original['source_isi_s'] == corpus['target']['isi_s'] and
             original['expected_source_ticks'] == corpus['target']['expected_source_ticks'], 'all_spans_input_not_the_common_target')
        value = deepcopy(original); teacher = original['teacher_first_isi_s']; frequency = original['frequency_hz']
        value.update(kind='axone_all_spans_local_m4_condition', runtime_execution_allowed=True,
            runtime_contract_id=f'P5-all-spans-local-m4-training-span{span}-v1',
            source_configuration_record={'workspace_path': row['workspace_path'], **measured},
            cold_initialization_reference=reference,
            expected_teacher_front_ticks={'rising': [math.ceil(teacher*frequency-1e-9)],
                'falling': [math.ceil((teacher+original['source']['pulse_width_s'])*frequency-1e-9)]})
        archive_path = data/original['receiver_reference']['archive_relative']
        need(record(archive_path)['sha256'] == original['receiver_reference']['archive_sha256'], 'all_spans_receiver_archive_changed')
        need(archive is None or archive == archive_path, 'all_spans_receiver_profiles_disagree'); archive = archive_path
        name = OUTPUT+'/'+row['id']+'.json'; write(name, value); configs.append(name); by_span[span].append(row['id'])
    need(all(len(ids) == 10 for ids in by_span.values()), 'all_spans_source_coverage_changed')
    write(OUTPUT+'/conditions.json', {'kind': 'axone_all_spans_local_m4_runtime_manifest', 'schema_version': 1,
        'condition_paths': configs, 'spans_ms': list(SPANS), 'condition_count': 50,
        'cold_initialization_reference': reference, 'scientific_result': None, 'models_executed': False})
    names = sources(root)+configs+[OUTPUT+'/conditions.json']; records = []
    for name in sorted(set(names)):
        raw = files.get(name)
        if raw is None:
            raw = (root/name).read_bytes()
        raw = raw.replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw),
                        'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    external = [{'name': name, 'path': str(path), **record(path)} for name, path in (
        ('archive_marker', data/'archive.root.json'), ('receiver_archive', archive),
        ('cold_analysis_pointer', a.cold_analysis_pointer), ('cold_native_pointer', a.cold_native_pointer))]
    common = {'schema_version': 1, 'test_target': 'Test_PulseLib_StorageComponents', 'source_records': records,
        'archive_id': a.archive_id, 'data_root': str(data),
        'preparation_source_commit': a.root_commit, 'runtime_execution_allowed': True,
        'cold_initialization_reference': reference, 'external_data_inputs': external, 'capacity_policy': policy,
        'runtime_configurations_total': 50, 'classification_evaluated': False, 'scientific_result': None,
        'models_executed_by_generator': False}
    init_id = 'P5-all-spans-local-m4-initialization-v1'
    write(BASE+'/protocols/'+init_id+'.json', dict(common, protocol_id=init_id,
        kind='axone_all_spans_local_m4_initialization_contract', model_calculate_called_by_tests=False,
        expected_test_ids=['P5AllSpansLocalM4/AxoneLocalM4Study.ConstructsCompleteColdGraphWithoutCalculation/'+row['id'] for row in rows],
        execution_limits=limits(False), capacity_case_id='p5_all_spans_local_m4_initialization_v1'))
    for span, ids in by_span.items():
        protocol_id = f'P5-all-spans-local-m4-training-span{span}-v1'
        write(BASE+'/protocols/'+protocol_id+'.json', dict(common, protocol_id=protocol_id,
            kind='axone_all_spans_local_m4_span_training_contract', span_ms=span,
            expected_test_ids=['AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork']+[
                'P5AllSpansLocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/'+case_id for case_id in ids],
            execution_limits=limits(True), capacity_case_id=f'p5_all_spans_local_m4_span{span}_v1',
            maximum_training_windows=1280, maximum_training_samples=1280*30001,
            partition_rule='Exactly ten method/initial-state conditions for one duration; no duplicate scientific smoke.',
            resource_forecast_status='Conservative declared ceilings; no timing or selectivity result is claimed.'))
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'output-root', 'git-root', 'data-root', 'cold-analysis-pointer', 'cold-native-pointer',
                 'archive-adapter', 'gate-helper', 'capacity-directory'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('root-commit', 'archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        p.add_argument('--'+name, required=True)
    a = p.parse_args(); sys.dont_write_bytecode = True
    files = generate(a)
    print(json.dumps({'runtime_configurations': 50, 'duration_batches': 5, 'cold_cases': 50,
                      'files': len(files), 'models_executed': False}))


if __name__ == '__main__':
    main()
