"""Thirteen new-version engineering checks; no full foundation or scientific replay."""
from __future__ import annotations
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

KIND = 'axone_bank_feedback_targeted_contract'
COMPILED_ROOT = '4429c5d86a709e7a4d0b319f7756944dc9347958'
COMPILED_BIN = 'f89e1e6380397e0a215de0a2dd189cd0517cf101'
POLICY_BIN = '12bb41a81ba970cfaa4ed4913293d35b28f3f1ff'
POLICY_NAME = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-bank-feedback-targeted-v1.json'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS + 'Run-Server15NativeGate.py', SCRIPTS + 'bank_feedback_targeted_contract.py')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAME = '4429c5d8-axone-bank-release-01'
PROJECTION_NAME = '4429c5d8-bank-targeted-projection-01'
INDEX_NAME = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/bank-feedback-control-v1/index.json'
COHORT_ID = 'AxoneArborTrainingCohortCheck.RejectsDuplicateReceiversAndControllerNamesBeforeInsertion'
COHORT_FILES = ['duplicate-receiver.json', 'duplicate-controller.json', 'missing-receiver.json']
SOURCES = (
    'Tests/Integration/Libraries/CMakeLists.txt',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp',
    *('Tests/Integration/Support/' + name for name in (
        'AxoneBankFeedbackControl.h', 'AxonePrivateMutationManagedChecks.inc',
        'AxonePrivatePeerContinuationChecks.inc', 'AxoneArborInterleavedTrainingChecks.inc',
        'AxoneArborTrainingCohortChecks.inc', 'AxoneArborTrainingBindingChecks.inc',
        'AxoneArborManagedSequenceChecks.inc', 'AxoneArborFeedbackCohortChecks.inc',
        'AxoneArborLocalSequenceChecks.inc')),
    *('Libraries/Nmsdk-PulseLib/Core/' + name for name in (
        'NNeuronAxoneTimeLearner.h', 'NNeuronAxoneTimeLearner.cpp',
        'TimeLearner/AxoneManagedTraining.h', 'TimeLearner/AxoneManagedTraining.cpp',
        'TimeLearner/AxoneLocalTraining.h', 'TimeLearner/AxoneLocalTraining.cpp',
        'TimeLearner/AxoneArborTrainingBinding.h', 'TimeLearner/AxoneArborTrainingBinding.cpp',
        'TimeLearner/AxoneArborFeedbackCohort.inc', 'TimeLearner/AxoneArborInterleavedTraining.h',
        'TimeLearner/AxoneArborInterleavedTraining.cpp', 'TimeLearner/AxoneReceiverEdit.h',
        'TimeLearner/AxoneReceiverEdit.cpp', 'TimeLearner/AxonePrivateMutation.h', 'TimeLearner/AxonePeerContinuation.h',
        'TimeLearner/AxoneArborAttachment.h', 'TimeLearner/AxoneArborAttachment.cpp')),
)


def need(condition, reason):
    if not condition:
        raise ValueError('bank_targeted_' + reason)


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
    raw = (Path(source) / name).read_bytes().replace(b'\r\n', b'\n')
    return dict(workspace_path=name, canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                    '-C', str(repo), *args], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def policy():
    raw = git(CACHE / 'Bin', 'show', POLICY_BIN + ':' + POLICY_NAME)
    value = json.loads(raw)
    need(value['kind'] == 'axone_bank_feedback_targeted_source_protocol' and value['schema_version'] == 1, 'source_policy')
    need(value['runtime_execution_allowed'] is False and value['compiled_root_commit'] == COMPILED_ROOT and
         value['compiled_bin_commit'] == COMPILED_BIN and value['compiled_CPP_namespace_files'] == 615, 'policy_versions')
    need(value['expected_count'] == 13 and value['positive_bank_controls'] == value['passive_no_write_controls'] == 6 and
         value['cohort_rejections'] == 1 and len(value['expected_test_ids']) == len(set(value['expected_test_ids'])) == 13, 'policy_count')
    need(value['maximum_wall_seconds'] == 21600 and value['maximum_memory_bytes'] == 8 * 1024**3 and
         value['maximum_expected_primary_bytes'] == 2 * 1024**3, 'policy_limits')
    need(value['old_native175_repeated'] is value['old_native195_repeated'] is value['old_native216_repeated'] is value['full_P8_completed'] is False,
         'old_or_full_claim')
    return value, dict(bin_commit=POLICY_BIN, workspace_path='Bin/' + POLICY_NAME,
                       canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def contract(source, tools):
    source = Path(source)
    need(type(tools) is dict and set(tools) == {'root_commit', 'records'}, 'tools_shape')
    need(type(tools['root_commit']) is str and re.fullmatch('[0-9a-f]{40}', tools['root_commit']) is not None, 'tools_commit')
    need(type(tools['records']) is list and [r.get('workspace_path') for r in tools['records']] == list(TOOLS), 'tools_inventory')
    for row in tools['records']:
        need(set(row) == {'workspace_path', 'canonical_lf_bytes', 'canonical_lf_sha256'} and type(row['canonical_lf_bytes']) is int and
             row['canonical_lf_bytes'] > 0 and re.fullmatch('[0-9a-f]{64}', row['canonical_lf_sha256']) is not None, 'tools_record')
    declared, policy_record = policy()
    index_raw = (source / INDEX_NAME).read_bytes().replace(b'\r\n', b'\n')
    reference = declared['original_bank_index']
    need(reference['workspace_path'] == INDEX_NAME and len(index_raw) == reference['canonical_lf_bytes'] and
         hashlib.sha256(index_raw).hexdigest() == reference['canonical_lf_sha256'], 'original_index_changed')
    index = json.loads(index_raw)
    need(index['count'] == len(index['conditions']) == 12 and index['positive'] == index['negative'] == 6, 'control_index')
    names, cells, selected = list(SOURCES) + [INDEX_NAME], set(), []
    for row in index['conditions']:
        name = str(Path(INDEX_NAME).parent / row['file']).replace('\\', '/')
        need(Path(row['file']).name == row['file'], 'condition_path')
        raw = (source / name).read_bytes().replace(b'\r\n', b'\n')
        need(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'], 'condition_bytes_changed')
        c = json.loads(raw)
        need(c['native_test_id'] == row['native_test_id'] and c['condition_id'] == row['condition_id'], 'condition_identity')
        active = c['control'] == 'active_feedback'
        cells.add((c['family'], c['normalization'], c['control']))
        need(c['source']['class'] == 'NPulseGeneratorTransit' and c['source']['source_isi_s'] == [.01, .08] and
             c['source']['frequency_hz'] == 2000 and c['source']['whole_packet_on_every_path'] is True, 'whole_ordinary_source')
        need(c['actor']['threshold_v'] == (.0035 if active else 1.) and c['cohort']['peer_threshold_v'] == 1. and
             c['actor']['amplitude_target'] == 'CapturedPerInput', 'physical_control_profile')
        need(c['measurement']['end_tick'] == 600 and c['measurement']['amplitude_absolute_tolerance_v'] == (1e-8 if active else 0.) and
             c['measurement']['amplitude_relative_tolerance'] == (1e-4 if active else 0.), 'measurement_protocol')
        need(c['expected']['receiving_bank_write_required'] == c['expected']['actual_actor_feedback_required'] == active, 'control_expectation')
        suite, test = c['native_test_id'].split('.')
        filename = {'managed': 'AxonePrivateMutationManagedChecks.inc', 'peer': 'AxonePrivatePeerContinuationChecks.inc',
                    'interleaved': 'AxoneArborInterleavedTrainingChecks.inc'}[c['family']]
        need(re.search(r'TEST_F\(' + re.escape(suite) + r',\s*' + re.escape(test) + r'\)',
                       (source / 'Tests/Integration/Support' / filename).read_text(encoding='utf-8')) is not None, 'actual_test_missing')
        names.append(name)
        selected.append(c['native_test_id'])
    need(cells == {(f, n, c) for f in ('managed', 'peer', 'interleaved') for n in ('SynapseCount', 'TipResistance')
                   for c in ('active_feedback', 'passive_no_write')}, 'factor_cells')
    cohort_ref = declared['cohort_condition']
    cohort_raw = git(CACHE / 'Bin', 'show', POLICY_BIN + ':' + cohort_ref['workspace_path'][4:])
    need(len(cohort_raw) == cohort_ref['canonical_lf_bytes'] and hashlib.sha256(cohort_raw).hexdigest() == cohort_ref['canonical_lf_sha256'], 'cohort_condition')
    cohort = json.loads(cohort_raw)
    need(cohort['native_test_id'] == COHORT_ID and cohort['new_only_files'] == COHORT_FILES and cohort['training_started'] is False, 'cohort_profile')
    cpp = (source / 'Tests/Integration/Support/AxoneArborTrainingCohortChecks.inc').read_text(encoding='utf-8')
    need(all('CohortReject(b,specs,"' + name + '")' in cpp for name in COHORT_FILES), 'new_only_names_not_fixed')
    header = (source / 'Tests/Integration/Support/AxoneBankFeedbackControl.h').read_text(encoding='utf-8')
    need('zone->Threshold=.0035;' in header and 'amplitudeAbsolute=1e-8;' in header and 'amplitudeRelative=1e-4;' in header, 'actual_control_constants')
    selected.append(COHORT_ID)
    need(selected == declared['expected_test_ids'] and len(selected) == len(set(selected)) == 13, 'targeted_inventory')
    return dict(kind=KIND, schema_version=1, protocol_id=declared['protocol_id'], runtime_execution_allowed=True,
                compiled_root_commit=COMPILED_ROOT, metadata_tools=tools, metadata_policy=policy_record,
                test_target='Test_PulseLib_StorageComponents', expected_test_ids=selected,
                source_records=[source_record(source, name) for name in names],
                maximum_wall_seconds=21600, maximum_memory_bytes=8 * 1024**3, maximum_expected_primary_bytes=2 * 1024**3,
                ordinary_pulse_source=True, whole_packet_on_every_branch=True, receiver_counts=[1, 2],
                source_pattern_scope='Engineering M=2/2000 Hz, new physical feedback and passive controls only.',
                normalization_parameter_location='receiving_neuron', axonal_mutation_parameter='DelayTime',
                old_native175_repeated=False, old_native195_repeated=False, old_native216_repeated=False,
                full_P8_completed=False, scientific_result=None, independent_Cal_Test_required=True)


def validate(value, source):
    need(type(value) is dict and value == contract(source, value.get('metadata_tools')), 'recipe_changed')


def admit_source(value, source, producer):
    need(git(source, 'rev-parse', 'HEAD').decode().strip() == COMPILED_ROOT, 'compiled_source')
    validate(value, source)
    tools = value['metadata_tools']
    need(git(CACHE, 'rev-parse', tools['root_commit'] + ':Bin').decode().strip() == POLICY_BIN, 'producer_policy_gitlink')
    paths = (Path(producer), Path(producer).with_name('bank_feedback_targeted_contract.py'))
    for row, path in zip(tools['records'], paths):
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        need(source_record(path.parent, path.name) == dict(row, workspace_path=path.name), 'metadata_tool_changed')
        need(git(CACHE, 'show', tools['root_commit'] + ':' + row['workspace_path']) == raw, 'metadata_tool_not_published')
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
    """Read the actual closed build and companion; do not promote its owner."""
    source, data = Path(source), Path(data)
    base = CONTROL / 'bank-sdk286-owner-01'
    review = data / 'Reviews/bank-sdk286-build-01'
    owner_path, controller_path = base / 'result.json', base / 'build-controller/result.json'
    owner, controller = read(owner_path), read(controller_path)
    job, identity, request = (read(review / name) for name in ('result.json', 'owned-process.json', 'request.json'))
    need(owner['finished'] and not owner['complete'] and owner['build_owned_job'] == job and owner['build_result'] == controller,
         'original_build_not_closed')
    need(controller['finished'] and controller['complete'] and controller['full_sdk_compiled'] and
         controller['compiled_root'] == COMPILED_ROOT and controller['models_executed'] is False and
         controller['physical_tests_executed'] == 0 and controller['required_linked_inventory'] == 302 and
         controller['physical_bank_conditions'] == 12 and controller['build_profile_returncode'] == 0, 'full_build_not_completed')
    prep = owner['preparation_owned_job']
    need(prep['execution'] == 'completed' and prep['validity'] == 'valid' and prep['returncode'] == 0 and
         prep['all_processes_closed'] and not prep['descendants_terminated'] and owner['preparation']['complete'] and
         owner['preparation']['cpp_namespace_files'] == 615 and owner['preparation']['restored_paths_checked'] == 48, 'preparation_not_accepted')
    need(job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and
         job['execution'] == 'descendants_remaining' and job['descendants_terminated'] and
         job['descendants_at_main_exit'] == job['job_pids_after_main_signal'] == [16276], 'original_build_job_changed')
    need(job['job_name'] == request['job_name'] == identity['job_name'] and identity['pid'] == 6124 and
         identity['creation_filetime'] == job['process_times']['creation_filetime'] == '134410707589279149', 'build_identity')
    need(request['memory_bytes'] == 8 * 1024**3 and request['maximum_processes'] == 64 and
         request['maximum_wall_seconds'] == 21600 and request['arguments'] == ['--build'], 'build_limits')
    declaration_path = CONTROL / 'bank-sdk286-source-01/source.json'
    declaration = read(declaration_path)
    entry = CONTROL / 'prepare-build-bank-sdk-286.py'
    need(declaration['compiled_root'] == COMPILED_ROOT and raw_record(entry) == declaration['entry_record'] and
         request['entry'] == dict(path=str(entry), size=declaration['entry_record']['bytes'], sha256=declaration['entry_record']['sha256']), 'build_entry')
    need(git(CACHE, 'show', declaration['producer_root'] + ':' + declaration['workspace_path']) == entry.read_bytes(), 'build_entry_not_published')
    original_path = base / 'auxiliary-observer.json'
    original = read(original_path)
    need(original == owner['auxiliary_observer'] and original['finished'] and not original['complete'] and
         'incomplete_windows_job_membership' in original['error'], 'original_observer_failure_changed')
    observer_path = CONTROL / 'bank-sdk286-query-observer-01/result.json'
    observer_owner_path = CONTROL / 'bank-sdk286-observer-owner-01/result.json'
    observer, observer_owner = read(observer_path), read(observer_owner_path)
    observer_job = observer_owner['owned_job']
    need(observer_owner['finished'] and observer_owner['complete'] and observer_owner['verification'] == record(observer_path) and
         observer_job['execution'] == 'completed' and observer_job['validity'] == 'valid' and observer_job['returncode'] == 0 and
         observer_job['all_processes_closed'] and not observer_job['descendants_terminated'], 'companion_not_accepted')
    need(observer['finished'] and observer['complete'] and observer['original_build_job'] == job and
         observer['observed_build_main'] == identity and observer['main_same_handle_exit_times'] == job['process_times'] and
         observer['processes_stopped'] is False and observer['build_limits_changed'] is False and
         observer['compiler_repeated'] is False and observer['build_restarted'] is False, 'companion_build_binding')
    need(observer['original_observer'] == dict(path=str(original_path), **raw_record(original_path), earlier_records=len(original['auxiliaries'])),
         'original_partial_observer_changed')
    residuals = observer['final_residual_witnesses']
    need(len(residuals) == 1 and residuals[0]['pid'] == 16276, 'final_auxiliary_witness')
    residual = residuals[0]
    expected_image = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe')
    need(residual['job_membership_verified'] and residual['query_handle_retained'] and
         residual['same_identity_in_original_partial_observer'] and os.path.samefile(residual['executable'], expected_image) and
         raw_record(expected_image) == residual['image_record'] and residual['creation_filetime'] ==
         residual['same_handle_exit_times']['creation_filetime'] == '134410708087066683' and
         int(residual['same_handle_exit_times']['exit_filetime']) >= int(job['process_times']['exit_filetime']), 'auxiliary_identity')
    built_path = data / 'Builds/build-axone-bank-4429c5d8-01/build-result.json'
    built = read(built_path)
    need(built['completed'] and built['error'] is None and all(built[k] == 0 for k in ('configure_exit', 'build_exit', 'deployment_exit')), 'build_commands')
    targets = ['Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/' + name + '.obj'
               for name in ('Test_PulseLib_AxoneManagedTraining.cpp', 'Test_PulseLib_AxoneNativeProbe.cpp')]
    need([r['target'] for r in built['preflight_exits']] == targets and all(r['exit_code'] == 0 for r in built['preflight_exits']), 'actual_objects_not_compiled')
    inventory_path = base / 'build-controller/native-inventory.stdout.log'
    need(0 < inventory_path.stat().st_size <= 2 * 1024**2, 'inventory_size')
    ids, suite = set(), None
    for line in inventory_path.read_text(encoding='utf-8-sig').splitlines():
        if line and not line.startswith(' ') and line.split('#', 1)[0].strip().endswith('.'):
            suite = line.split('#', 1)[0].strip()[:-1]
        elif suite and line.startswith('  ') and line.strip():
            ids.add(suite + '.' + line.strip().split()[0])
    old = read(source / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-m4-full-sdk-v1.json')['expected_test_ids']
    targeted = policy()[0]['expected_test_ids']
    need(len(old) == 296 and len(set(old) | set(targeted)) == 302 and (set(old) | set(targeted)) <= ids, 'actual_linked_inventory')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure = source_closure(source)
    need(closure == controller['source_before'] and closure['root']['head'] == COMPILED_ROOT and all(r['status'] == '' and
         ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in closure.values()), 'compiled_closure_changed')
    for name, before in owner['preparation']['reference_sources'].items():
        need(source_closure(source.parent / name) == before, 'earlier_SDK_changed')
    expected_cache = Path(r'C:\Projects\nmsdk-axone-builds') / BUILD_NAME / 'CMakeCache.txt'
    need(Path(cache).resolve() == expected_cache.resolve() and expected_cache.is_file(), 'actual_cache')
    evidence = [owner_path, controller_path, review / 'result.json', review / 'owned-process.json', review / 'request.json',
                original_path, observer_path, observer_owner_path, built_path, inventory_path, declaration_path, entry, expected_cache]
    return dict(compiled_root=COMPILED_ROOT, source_closure=closure, linked_required_inventory=302, targeted_ids=targeted,
                cache=record(expected_cache), residual_process=residual, evidence=[record(path) for path in evidence],
                original_build_owner_promoted=False, original_observer_failure_preserved=True,
                compiler_repeated=False, inventory_command_repeated=False, models_executed=False)


def admit_runtime(value, source, producer, *, data, runtime, cache, wall_seconds, memory_bytes, partition, case_id):
    result = admit_source(value, source, producer)
    need(partition == 'all' and case_id is None, 'complete_targeted13_required')
    need(wall_seconds == value['maximum_wall_seconds'] and memory_bytes == value['maximum_memory_bytes'], 'limits_changed')
    proof_path = Path(data) / 'Reviews/bank-sdk287-artifacts-01/verification.json'
    owner_path = CONTROL / 'bank-sdk287-artifacts-owner-01/result.json'
    proof, owner = read(proof_path), read(owner_path)
    job = owner['owned_job']
    need(owner['finished'] and owner['complete'] and job['execution'] == 'completed' and job['validity'] == 'valid' and
         job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'], 'artifact_owner_not_accepted')
    need(owner['verification'] == record(proof_path), 'artifact_proof_changed_after_owner')
    need(proof['finished'] and proof['complete'] and proof['compiled_root'] == COMPILED_ROOT and proof['linked_required_inventory'] == 302 and
         proof['targeted_ids'] == value['expected_test_ids'] and proof['original_build_owner_promoted'] is False, 'closed_artifacts_not_admitted')
    need(Path(runtime).resolve() == (Path(data) / 'Runtime' / PROJECTION_NAME).resolve() and
         inventory(runtime) == proof['runtime_files'], 'runtime_projection_changed')
    need(Path(cache).resolve() == (Path(r'C:\Projects\nmsdk-axone-builds') / BUILD_NAME / 'CMakeCache.txt').resolve() and
         raw_record(cache) == {k: proof['cache'][k] for k in ('bytes', 'sha256')}, 'cache_changed')
    for row in proof['evidence']:
        need(raw_record(row['path']) == {k: row[k] for k in ('bytes', 'sha256')}, 'closed_evidence_changed')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure = source_closure(Path(source))
    need(closure == proof['source_closure'] and all(r['status'] == '' and
         ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in closure.values()), 'source_closure_changed')
    result.update(scope='targeted13_completed_artifacts_and_separate_metadata_tools_only', full_P8_accepted=False,
                  source_closure=closure, artifact_admission=record(proof_path), artifact_owner=record(owner_path),
                  runtime_files=proof['runtime_files'], cache=record(cache))
    return result
