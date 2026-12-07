"""Seventeen startup/interleaving regressions, separate from scientific P8."""
from __future__ import annotations
import hashlib
import json
import re
import subprocess
from pathlib import Path

KIND = 'axone_interleaved_startup_targeted_contract'
COMPILED_ROOT = 'd23db61ea8a51d341b88c1be1fb756560437b141'
COMPILED_BIN = '512fd6363bc836cc16e9f70622ac94797b93913f'
PULSE = '20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
POLICY_BIN = '50a8ce57e25c8f7b6f005f5c686b01a10c55f93b'
POLICY_NAME = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-startup-targeted-v1.json'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS + 'Run-Server15NativeGate.py', SCRIPTS + 'startup_targeted_contract.py')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAME = 'd23db61e-axone-startup-release-01'
PROJECTION_NAME = 'd23db61e-startup-targeted-projection-01'
CONFIG_NAME = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-startup-packets-source-v1.json'
FULL_NAME = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-startup-full-sdk-v1.json'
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
    CONFIG_NAME, FULL_NAME,
)


def need(condition, reason):
    if not condition:
        raise ValueError('startup_targeted_' + reason)


def read(path):
    path = Path(path)
    need(0 < path.stat().st_size <= 1024**2, 'metadata_size')
    return json.loads(path.read_bytes())


def raw_record(path):
    path = Path(path)
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def record(path):
    return dict(path=str(path), **raw_record(path))


def source_record(source, name):
    raw = (Path(source) / name).read_bytes()
    need(b'\0' not in raw, 'nontext_source_record')
    raw.decode('utf-8-sig')
    raw = raw.replace(b'\r\n', b'\n')
    return dict(workspace_path=name, canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def policy():
    raw = git(CACHE / 'Bin', 'show', POLICY_BIN + ':' + POLICY_NAME)
    value = json.loads(raw)
    need(value['kind'] == 'axone_interleaved_startup_targeted_source_protocol' and value['schema_version'] == 1, 'source_policy')
    need(value['runtime_execution_allowed'] is False and value['compiled_root_commit'] == COMPILED_ROOT and
         value['compiled_bin_commit'] == COMPILED_BIN and value['compiled_pulse_commit'] == PULSE and
         value['compiled_CPP_namespace_files'] == 615 and value['required_linked_inventory_count'] == 306, 'policy_versions')
    need(value['expected_count'] == len(value['expected_test_ids']) == len(set(value['expected_test_ids'])) == 17, 'policy_count')
    need(value['source_configuration'] == CONFIG_NAME and value['source_profile'] == dict(
        dataset_class='NDatasetMatrix', generator_class='NPulseGeneratorTransit', M=2, frequency_hz=2000,
        end_tick=600, one_generator_full_packet_to_every_path=True, receiver_counts=[2, 4, 8, 16], engineering_only=True), 'source_profile')
    need(value['interleaving_unit'] == 'safe_algorithm_step' and not value['strict_window_round_robin_verified'], 'schedule_claim')
    need(value['maximum_wall_seconds'] == 86400 and value['maximum_memory_bytes'] == 8*1024**3 and
         value['maximum_expected_primary_bytes'] == 8*1024**3, 'policy_limits')
    need(value['old_native195_repeated'] is value['old_native216_repeated'] is value['full_P8_completed'] is False, 'old_or_full_claim')
    return value, dict(bin_commit=POLICY_BIN, workspace_path='Bin/' + POLICY_NAME,
                       canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def contract(source, tools):
    source = Path(source)
    need(type(tools) is dict and set(tools) == {'root_commit', 'records'}, 'tools_shape')
    need(type(tools['root_commit']) is str and re.fullmatch('[0-9a-f]{40}', tools['root_commit']) is not None, 'tools_commit')
    need(type(tools['records']) is list and [row.get('workspace_path') for row in tools['records']] == list(TOOLS), 'tools_inventory')
    for row in tools['records']:
        need(set(row) == {'workspace_path', 'canonical_lf_bytes', 'canonical_lf_sha256'} and type(row['canonical_lf_bytes']) is int and
             row['canonical_lf_bytes'] > 0 and re.fullmatch('[0-9a-f]{64}', row['canonical_lf_sha256']) is not None, 'tools_record')
    declared, reference = policy()
    for name in (CONFIG_NAME, FULL_NAME):
        raw = git(CACHE / 'Bin', 'show', COMPILED_BIN + ':' + name[4:])
        need((source / name).read_bytes().replace(b'\r\n', b'\n') == raw, 'source_configuration_changed')
    config = read(source / CONFIG_NAME)
    need(config['pulse_source_commit'] == PULSE and config['expected_interleaved_fixture_count'] == 26 and
         config['expected_targeted_fixture_count'] == 17 and not config['runtime_execution_allowed'], 'compiled_source_configuration')
    selected = [SUITE + name for name in config['new_native_tests'] + config['targeted_existing_native_tests']]
    need(selected == declared['expected_test_ids'], 'selected_cases_changed')
    need(config['source']['generator_class'] == 'NPulseGeneratorTransit' and config['source']['whole_packet_to_every_path'] is True and
         config['source']['source_isi_s_by_receiver'] == [[.01, .08], [.01, .07]], 'whole_ordinary_source')
    text = (source / 'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc').read_text(encoding='utf-8')
    names = re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)', text)
    need(len(names) == len(set(names)) == 26 and set(selected) <= {SUITE + name for name in names}, 'actual_test_missing')
    need('#include "../Support/AxoneArborInterleavedTrainingChecks.inc"' in
         (source / 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text(encoding='utf-8'), 'actual_translation_unit_include')
    cpp = (source / 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp').read_text(encoding='utf-8')
    need('s.SelectPacket(i,true);' in cpp and '++s.initializedSessions;' in cpp and
         'arbor_interleaved_packet_requires_ordered_session_initialization' in cpp, 'startup_selection_not_fixed')
    return dict(kind=KIND, schema_version=1, protocol_id=declared['protocol_id'], runtime_execution_allowed=True,
        compiled_root_commit=COMPILED_ROOT, metadata_tools=tools, metadata_policy=reference,
        test_target='Test_PulseLib_StorageComponents', expected_test_ids=selected,
        source_records=[source_record(source, name) for name in SOURCES],
        maximum_wall_seconds=86400, maximum_memory_bytes=8*1024**3, maximum_expected_primary_bytes=8*1024**3,
        ordinary_pulse_source=True, whole_packet_on_every_branch=True, receiver_counts=[2, 4, 8, 16],
        source_pattern_scope='Engineering M=2/2000 Hz, whole-packet startup and safe-step interleaving only.',
        interleaving_unit='safe_algorithm_step', strict_window_round_robin_verified=False,
        normalization_parameter_location='receiving_neuron', axonal_mutation_parameter='DelayTime',
        artifact_admission_required=True, old_native195_repeated=False, old_native216_repeated=False,
        full_P8_completed=False, scientific_result=None, independent_Cal_Test_required=True)


def validate(value, source):
    need(type(value) is dict and value == contract(source, value.get('metadata_tools')), 'recipe_changed')


def admit_source(value, source, producer):
    need(git(source, 'rev-parse', 'HEAD').decode().strip() == COMPILED_ROOT, 'compiled_source')
    validate(value, source)
    tools = value['metadata_tools']
    need(git(CACHE, 'rev-parse', tools['root_commit'] + ':Bin').decode().strip() == POLICY_BIN, 'producer_policy_gitlink')
    paths = (Path(producer), Path(producer).with_name('startup_targeted_contract.py'))
    for row, path in zip(tools['records'], paths):
        need(source_record(path.parent, path.name) == dict(row, workspace_path=path.name), 'metadata_tool_changed')
        need(git(CACHE, 'show', tools['root_commit'] + ':' + row['workspace_path']) == path.read_bytes().replace(b'\r\n', b'\n'), 'metadata_tool_not_published')
    return dict(compiled_root_commit=COMPILED_ROOT, metadata_tools=tools, original_compiled_SDK_not_modified=True,
                gate_producer=record(paths[0]), contract_helper=record(paths[1]))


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
    source, data = Path(source), Path(data)
    base = CONTROL / 'startup-sdk306-owner-01'
    review = data / 'Reviews/startup-sdk306-build-01'
    owner_path, controller_path = base / 'result.json', base / 'build-controller/result.json'
    owner, controller = read(owner_path), read(controller_path)
    job, identity, request = (read(review / name) for name in ('result.json', 'owned-process.json', 'request.json'))
    need(owner['finished'] and controller['finished'] and controller['complete'] and controller['full_sdk_compiled'] and
         controller['compiled_root'] == COMPILED_ROOT and controller['required_linked_inventory'] == 306 and
         controller['targeted_native_count'] == 17 and controller['all_six_reference_sources_unchanged'], 'build_not_finished')
    need(owner['build_owned_job'] == job and job['all_processes_closed'] and job['validity'] == 'valid' and job['returncode'] == 0, 'build_job_not_closed')
    need(identity['pid'] == 12620 and identity['creation_filetime'] == job['process_times']['creation_filetime'] == '134410942435370649', 'build_identity')
    need(request['memory_bytes'] == 8*1024**3 and request['maximum_processes'] == 64 and
         request['maximum_wall_seconds'] == 21600 and request['arguments'] == ['--build'], 'build_limits')
    declaration_path = CONTROL / 'startup-sdk306-source-01/source.json'
    declaration = read(declaration_path)
    entry = CONTROL / 'prepare-build-interleaved-sdk-306.py'
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    need(declaration['compiled_root'] == COMPILED_ROOT and raw_record(entry) == declaration['entry_record'] and
         request['entry'] == file_record(entry), 'build_entry')
    need(git(CACHE, 'show', declaration['producer_root'] + ':' + declaration['workspace_path']) == entry.read_bytes(), 'build_entry_not_published')
    observer_path = base / 'auxiliary-observer.json'
    observer = read(observer_path)
    need(observer == owner['auxiliary_observer'] and observer['finished'] and observer['complete'], 'auxiliary_observer_not_closed')
    if natural(job):
        need(owner['complete'], 'natural_owner_not_complete')
    else:
        need(not owner['complete'] and job['execution'] == 'descendants_remaining' and job['descendants_terminated'], 'original_refusal_not_preserved')
        held = {row['pid']: row for row in observer['auxiliaries']}
        need(bool(job['descendants_at_main_exit']) and set(job['descendants_at_main_exit']) <= set(held), 'unknown_residual')
        for pid in job['descendants_at_main_exit']:
            row = held[pid]
            need(Path(row['executable']).name.lower() in ('vctip.exe', 'mspdbsrv.exe', 'conhost.exe') and
                 row['job_membership_verified'] and row['query_handle_retained'] and
                 row['same_handle_exit_times']['creation_filetime'] == row['creation_filetime'] and
                 int(row['same_handle_exit_times']['exit_filetime']) >= int(job['process_times']['exit_filetime']), 'residual_identity')
    build_path = data / 'Builds' / 'build-axone-startup-d23db61e-01/build-result.json'
    built = read(build_path)
    need(built['completed'] and built['error'] is None and all(built[key] == 0 for key in ('configure_exit', 'build_exit', 'deployment_exit')), 'actual_build_profile_failed')
    full = read(source / FULL_NAME)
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
    selected = policy()[0]['expected_test_ids']
    need(controller['targeted_native_test_ids'] == sorted(selected) and set(selected) <= ids, 'actual_target_inventory')
    retained = read(source / ('Bin/' + full['inventory_sources']['retained296']))['expected_test_ids']
    banks = read(source / ('Bin/' + full['inventory_sources']['bank_controls12']))['conditions']
    startup = read(source / CONFIG_NAME)
    required = set(retained) | {row['native_test_id'] for row in banks} | {SUITE + name for name in startup['new_native_tests']}
    need(len(required) == 306 and required <= ids, 'actual_full_inventory')
    evidence = [owner_path, controller_path, observer_path, declaration_path, entry, build_path, stdout,
                review/'result.json', review/'owned-process.json', review/'request.json', review/'limits-before-exec.json']
    return dict(compiled_root=COMPILED_ROOT, linked_required_inventory=306, targeted_ids=selected,
                original_build_owner_promoted=False, original_build_owner_complete=owner['complete'],
                source_closure=controller['source_before'], cache=record(cache), evidence=[record(path) for path in evidence])


def admit_runtime(value, source, producer, *, data, runtime, cache, wall_seconds, memory_bytes, partition, case_id):
    need(wall_seconds == 86400 and memory_bytes == 8*1024**3 and partition == 'all' and case_id is None, 'limits_changed')
    result = admit_source(value, source, producer)
    proof_path = Path(data) / 'Reviews/startup-targeted307-artifacts-01/verification.json'
    owner_path = CONTROL / 'startup-targeted307-artifacts-owner-01/result.json'
    proof, owner = read(proof_path), read(owner_path)
    need(owner['finished'] and owner['complete'] and natural(owner['owned_job']) and
         owner['verification'] == record(proof_path), 'artifact_owner_not_accepted')
    need(proof['finished'] and proof['complete'] and proof['compiled_root'] == COMPILED_ROOT and
         proof['linked_required_inventory'] == 306 and proof['targeted_ids'] == value['expected_test_ids'] and
         proof['original_build_owner_promoted'] is False, 'closed_artifacts_not_admitted')
    need(Path(runtime).resolve() == (Path(data)/'Runtime'/PROJECTION_NAME).resolve() and
         inventory(runtime) == proof['runtime_files'], 'runtime_projection_changed')
    need(Path(cache).resolve() == (Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME/'CMakeCache.txt').resolve() and
         raw_record(cache) == {key: proof['cache'][key] for key in ('bytes', 'sha256')}, 'cache_changed')
    for row in proof['evidence']:
        need(raw_record(row['path']) == {key: row[key] for key in ('bytes', 'sha256')}, 'closed_evidence_changed')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(Path(source)) == proof['source_closure'], 'source_closure_changed')
    result.update(scope='targeted17_completed_artifacts_and_separate_metadata_tools_only', full_P8_accepted=False,
                  source_closure=proof['source_closure'], artifact_admission=record(proof_path), artifact_owner=record(owner_path),
                  runtime_files=proof['runtime_files'], cache=record(cache))
    return result
