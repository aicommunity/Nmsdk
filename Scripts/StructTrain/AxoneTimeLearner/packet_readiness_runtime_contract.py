"""Admit the new readiness21 against its own closed full build, never d23/17."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess

KIND = 'axone_interleaved_packet_readiness_runtime_contract'
ROOT = '686dbaf1267f2844f9eab939038617f0e9f7ae5c'
BIN = 'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9'
PULSE = 'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4'
RDK = 'd59225a760d62de3ebb5843a0355e8130d6d0dc0'
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS + 'Run-Server15NativeGate.py', SCRIPTS + 'packet_readiness_runtime_contract.py')
SOURCE_NAME = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/packet-readiness-source-v2/diagnostic-contract.json'
FULL_NAME = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-packet-readiness-full-sdk-v1.json'
BUILD_NAME = '686dbaf1-axone-packet-ready-release-01'
PROJECTION_NAME = '686dbaf1-packet-readiness21-projection-01'
SUITE = 'AxoneArborInterleavedTrainingCheck.'
SOURCES = (
    'Tests/Integration/Libraries/CMakeLists.txt',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp',
    *('Tests/Integration/Support/' + name for name in (
        'AxoneArborInterleavedTrainingChecks.inc', 'AxoneArborTrainingBindingChecks.inc',
        'AxoneArborManagedSequenceChecks.inc', 'AxoneArborFeedbackCohortChecks.inc',
        'AxoneArborLocalSequenceChecks.inc', 'AxoneBankFeedbackControl.h')),
    *('Libraries/Nmsdk-PulseLib/Core/' + name for name in (
        'NNeuronAxoneTimeLearner.h', 'NNeuronAxoneTimeLearner.cpp',
        'NAxoneSegment.cpp', 'NAxoneChain.cpp', 'NAxoneChainAndDelay.cpp', 'NAxoneTreeChain.cpp',
        'TimeLearner/AxoneManagedTraining.h', 'TimeLearner/AxoneManagedTraining.cpp',
        'TimeLearner/AxoneLocalTraining.h', 'TimeLearner/AxoneLocalTraining.cpp',
        'TimeLearner/AxoneArborTrainingBinding.h', 'TimeLearner/AxoneArborTrainingBinding.cpp',
        'TimeLearner/AxoneArborFeedbackCohort.inc', 'TimeLearner/AxoneArborInterleavedTraining.h',
        'TimeLearner/AxoneArborInterleavedTraining.cpp')),
    SOURCE_NAME, FULL_NAME,
)


def need(condition, reason):
    if not condition:
        raise ValueError('packet_readiness21_' + reason)


def read(path):
    path = Path(path)
    need(0 < path.stat().st_size <= 1024**2, 'metadata_size')
    return json.loads(path.read_bytes())


def raw_record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def record(path):
    return dict(path=str(path), **raw_record(path))


def source_record(source, name):
    raw = (Path(source) / name).read_bytes()
    need(b'\0' not in raw, 'nontext_source')
    raw.decode('utf-8-sig')
    raw = raw.replace(b'\r\n', b'\n')
    return dict(workspace_path=name, canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def contract(source, tools):
    source = Path(source)
    need(type(tools) is dict and set(tools) == {'root_commit', 'records'}, 'tools_shape')
    need(type(tools['root_commit']) is str and re.fullmatch('[0-9a-f]{40}', tools['root_commit']) is not None, 'tools_commit')
    need(type(tools['records']) is list and [row.get('workspace_path') for row in tools['records']] == list(TOOLS), 'tools_inventory')
    for row in tools['records']:
        need(set(row) == {'workspace_path', 'canonical_lf_bytes', 'canonical_lf_sha256'} and type(row['canonical_lf_bytes']) is int and
             row['canonical_lf_bytes'] > 0 and re.fullmatch('[0-9a-f]{64}', row['canonical_lf_sha256']) is not None, 'tools_record')
    for name in (SOURCE_NAME, FULL_NAME):
        published = git(CACHE / 'Bin', 'show', BIN + ':' + name[4:])
        need((source / name).read_bytes().replace(b'\r\n', b'\n') == published.replace(b'\r\n', b'\n'), 'source_configuration_changed')
    config, full = read(source / SOURCE_NAME), read(source / FULL_NAME)
    need(config['new_pulse_source'] == PULSE and config['CPP_namespace_files'] == 618 and
         config['interleaved_fixture_count'] == 30 and config['future_targeted_count'] == 21 and
         config['future_minimum_required_linked_count'] == 344 and not config['runtime_execution_allowed'], 'compiled_source_configuration')
    need(full['accepted_pulse'] == PULSE and full['required_linked_inventory_count'] == 344, 'full_build_profile')
    selected = config['future_targeted_test_ids']
    new = {SUITE + name for name in config['new_fixture_names']}
    need(len(selected) == len(set(selected)) == 21 and len(new) == 4 and
         set(selected) == set(config['retained_startup_test_ids']) | new, 'targeted_inventory')
    text = (source / 'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc').read_text(encoding='utf-8')
    names = re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)', text)
    need(len(names) == len(set(names)) == 30 and set(selected) <= {SUITE + name for name in names}, 'actual_test_missing')
    need('#include "../Support/AxoneArborInterleavedTrainingChecks.inc"' in
         (source / 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text(encoding='utf-8'), 'translation_unit_include')
    cpp = (source / 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp').read_text(encoding='utf-8')
    need(all(token in cpp for token in ('#include "NativeOperationChecks.h"', 'data->Build();',
         'arbor_interleaved_owned_packet_source_not_ready', 'RequireNativeOperationsUnchanged',
         's.SelectPacket(i,true);', 'invalid_whole_model_diagnostics')), 'owned_readiness_or_diagnostics_missing')
    return dict(kind=KIND, schema_version=1, protocol_id='P8-packet-readiness21-686dbaf1-v1',
        runtime_execution_allowed=True, compiled_root_commit=ROOT, metadata_tools=tools,
        test_target='Test_PulseLib_StorageComponents', expected_test_ids=selected,
        source_records=[source_record(source, name) for name in SOURCES],
        maximum_wall_seconds=86400, maximum_memory_bytes=8*1024**3, maximum_expected_primary_bytes=8*1024**3,
        ordinary_pulse_source=True, whole_packet_on_every_branch=True, receiver_counts=[2, 4, 8, 16],
        source_pattern_scope='Engineering M=2/2000 Hz plus four native source-lifecycle guards; not scientific M=4.',
        interleaving_unit='safe_algorithm_step', strict_window_round_robin_verified=False,
        source_subtree_reset_only_after_owned_packet_write=True, foreign_readiness_not_repaired=True,
        normalization_parameter_location='receiving_neuron', axonal_mutation_parameter='DelayTime',
        artifact_admission_required=True, old_native17_repeated=False, old_native195_repeated=False,
        old_native216_repeated=False, full_P8_completed=False, scientific_result=None, independent_Cal_Test_required=True)


def validate(value, source):
    need(type(value) is dict and value == contract(source, value.get('metadata_tools')), 'recipe_changed')


def admit_source(value, source, producer):
    source = Path(source)
    need(git(source, 'rev-parse', 'HEAD').decode().strip() == ROOT, 'compiled_source')
    for path, commit in (('Bin', BIN), ('Libraries/Nmsdk-PulseLib', PULSE), ('Rdk', RDK)):
        need(git(source, 'rev-parse', 'HEAD:' + path).decode().strip() == commit and
             git(source / path, 'rev-parse', 'HEAD').decode().strip() == commit, 'compiled_gitlink')
    validate(value, source)
    paths = (Path(producer), Path(producer).with_name('packet_readiness_runtime_contract.py'))
    for row, path in zip(value['metadata_tools']['records'], paths):
        need(source_record(path.parent, path.name) == dict(row, workspace_path=path.name), 'metadata_tool_changed')
        need(git(CACHE, 'show', value['metadata_tools']['root_commit'] + ':' + row['workspace_path']).replace(b'\r\n', b'\n') == path.read_bytes().replace(b'\r\n', b'\n'), 'metadata_tool_not_published')
    return dict(compiled_root_commit=ROOT, metadata_tools=value['metadata_tools'], gate_producer=record(paths[0]),
                contract_helper=record(paths[1]), original_compiled_SDK_not_modified=True)


def inventory(root):
    result = {}
    for path in sorted(Path(root).rglob('*')):
        need(not path.is_symlink() and not path.is_junction(), 'runtime_reparse')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = raw_record(path)
    return result


def semantic_flags(admission):
    return dict(axon_cohort_verifier_sha256=admission['contract_helper']['sha256'],
                axon_cohort_tools_commit=admission['metadata_tools']['root_commit'])


def completed_build(source, *, data, cache):
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    source, data = Path(source), Path(data)
    base = CONTROL / 'packet-ready-sdk322-owner-02'
    review = data / 'Reviews/packet-ready-sdk322-build-01'
    owner_path, controller_path = base / 'result.json', base / 'build-controller/result.json'
    owner, controller = read(owner_path), read(controller_path)
    job, identity, request = (read(review / name) for name in ('result.json', 'owned-process.json', 'request.json'))
    need(owner['finished'] and owner['complete'] and controller['finished'] and controller['complete'] and
         controller['full_sdk_compiled'] and controller['compiled_root'] == ROOT and
         controller['required_linked_inventory'] == 344 and controller['targeted_native_count'] == 21 and
         controller['all_seven_reference_sources_unchanged'], 'build_not_finished')
    need(owner['build_owned_job'] == job and natural(job), 'build_job_not_naturally_closed')
    need(identity['pid'] == 5904 and identity['creation_filetime'] == job['process_times']['creation_filetime'] == '134411203940100265', 'build_identity')
    need(request['memory_bytes'] == 8*1024**3 and request['maximum_processes'] == 64 and
         request['maximum_wall_seconds'] == 21600 and request['arguments'] == ['--build'], 'build_limits')
    declaration_path = CONTROL / 'packet-ready-sdk322-source-02/source.json'
    declaration = read(declaration_path)
    entry = CONTROL / 'prepare-build-packet-ready-sdk-322-02.py'
    need(declaration['compiled_root'] == ROOT and raw_record(entry) == declaration['entry_record'] and
         request['entry'] == file_record(entry), 'build_entry')
    need(git(CACHE, 'show', ROOT + ':' + declaration['workspace_path']) == entry.read_bytes(), 'build_entry_not_published')
    observer_path = base / 'auxiliary-observer.json'
    observer = read(observer_path)
    need(observer == owner['auxiliary_observer'] and observer['finished'] and observer['complete'], 'auxiliary_observer_not_closed')
    syntax_owner_path = CONTROL / 'packet-readiness321-owner-02/result.json'
    syntax_path = data / 'Reviews/packet-readiness321-source-02/verification.json'
    syntax_owner, syntax = read(syntax_owner_path), read(syntax_path)
    need(syntax_owner['finished'] and syntax_owner['complete'] and natural(syntax_owner['owned_job']) and
         syntax_owner['verification'] == record(syntax_path) and syntax['complete'] and
         len(syntax['syntax']) == 2 and all(row['returncode'] == 0 for row in syntax['syntax']), 'syntax_not_accepted')
    build_path = data / 'Builds/build-axone-packet-ready-686dbaf1-01/build-result.json'
    built, full = read(build_path), read(source / FULL_NAME)
    need(built['completed'] and built['error'] is None and all(built[key] == 0 for key in ('configure_exit', 'build_exit', 'deployment_exit')), 'actual_build_profile_failed')
    need([row['target'] for row in built['preflight_exits']] == full['preflight_targets'] and
         all(row['exit_code'] == 0 for row in built['preflight_exits']), 'actual_object_preflights')
    need(source_closure(source) == controller['source_before'], 'compiled_source_changed')
    stdout = base / 'build-controller/native-inventory.stdout.log'
    need(0 < stdout.stat().st_size <= 2*1024**2, 'inventory_size')
    ids, suite = set(), None
    for line in stdout.read_text().splitlines():
        if line and not line.startswith(' ') and line.split('#', 1)[0].strip().endswith('.'):
            suite = line.split('#', 1)[0].strip()[:-1]
        elif suite and line.startswith('  ') and line.strip():
            ids.add(suite + '.' + line.strip().split()[0])
    config = read(source / SOURCE_NAME)
    selected = config['future_targeted_test_ids']
    need(controller['targeted_native_test_ids'] == sorted(selected) and set(selected) <= ids, 'actual_target_inventory')
    def compiled_document(name):
        return read(source / ('Bin/' + name))
    inputs = full['inventory_sources']
    old = set(compiled_document(inputs['retained296'])['expected_test_ids'])
    old |= {row['native_test_id'] for row in compiled_document(inputs['bank_controls12'])['conditions']}
    old |= {SUITE + name for name in compiled_document(inputs['startup'])['new_native_tests']}
    recognition = compiled_document(inputs['recognition'])
    capture = {'AxoneArborRecognitionCaptureCheck.' + name for name in recognition['fixed_M2_fixture_names']}
    capture |= {recognition['parameter_M4_suite'] + '.' + recognition['parameter_M4_test'] +
                f'/span{span}_{mode}_r2_relative' for span in (25, 50, 100, 200, 480) for mode in ('ns', 'rs')}
    required = old | capture | {SUITE + name for name in config['new_fixture_names']}
    need(len(old) == 306 and len(capture) == 34 and len(required) == 344 and required <= ids, 'actual_full_inventory')
    evidence = [owner_path, controller_path, observer_path, declaration_path, entry, build_path, stdout,
                syntax_owner_path, syntax_path, review/'result.json', review/'owned-process.json', review/'request.json']
    return dict(compiled_root=ROOT, linked_required_inventory=344, targeted_ids=selected,
                source_closure=controller['source_before'], cache=record(cache), evidence=[record(path) for path in evidence])


def admit_runtime(value, source, producer, *, data, runtime, cache, wall_seconds, memory_bytes, partition, case_id):
    need(wall_seconds == 86400 and memory_bytes == 8*1024**3 and partition == 'all' and case_id is None, 'limits_changed')
    result = admit_source(value, source, producer)
    proof_path = Path(data) / 'Reviews/packet-readiness324-artifacts-01/verification.json'
    owner_path = CONTROL / 'packet-readiness324-artifacts-owner-01/result.json'
    proof, owner = read(proof_path), read(owner_path)
    need(owner['finished'] and owner['complete'] and natural(owner['owned_job']) and
         owner['verification'] == record(proof_path), 'artifact_owner_not_accepted')
    need(proof['finished'] and proof['complete'] and proof['compiled_root'] == ROOT and
         proof['linked_required_inventory'] == 344 and proof['targeted_ids'] == value['expected_test_ids'], 'closed_artifacts_not_admitted')
    need(Path(runtime).resolve() == (Path(data)/'Runtime'/PROJECTION_NAME).resolve() and inventory(runtime) == proof['runtime_files'], 'runtime_projection_changed')
    need(Path(cache).resolve() == (Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME/'CMakeCache.txt').resolve() and
         raw_record(cache) == {key: proof['cache'][key] for key in ('bytes', 'sha256')}, 'cache_changed')
    for row in proof['evidence']:
        need(raw_record(row['path']) == {key: row[key] for key in ('bytes', 'sha256')}, 'closed_evidence_changed')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(Path(source)) == proof['source_closure'], 'source_closure_changed')
    result.update(scope='new_readiness21_completed_artifacts_only', full_P8_accepted=False,
                  source_closure=proof['source_closure'], artifact_admission=record(proof_path), artifact_owner=record(owner_path),
                  runtime_files=proof['runtime_files'], cache=record(cache))
    return result
