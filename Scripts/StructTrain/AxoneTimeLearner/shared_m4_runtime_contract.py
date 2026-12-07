"""One original shared-M4 condition per Native; closed artifacts and exact reader."""
from __future__ import annotations
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

KIND = 'axone_shared_m4_runtime_contract'
COMPILED_ROOT = '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
TOOLS_BIN = '35ef4781a3d7d64a6aaf86b342cbeed44175decf'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
INDEX = BASE + 'P8/shared-m4-physical-v1/index.json'
BUILD_PROTOCOL = BASE + 'protocols/P8-shared-m4-full-sdk-v1.json'
BUILD_NAME = '2d04abb4-axone-shared-release-01'
PROJECTION_NAME = '2d04abb4-shared-m4-projection-01'
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
CLAIMS = CONTROL / 'shared-m4-primary-claims-v1'
CAPACITY = CONTROL / 'shared-m4-primary-capacity-v1'
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
PROFILE = 'shared-m4-ten-native-1GiB-v1'
NATIVE_MEMORY = 1024**3
OUTER_MEMORY = 5 * 1024**3 // 4
READER_DEPENDENCIES = (SCRIPTS + 'shared_m4_observation.py', SCRIPTS + 'archived_axone_wiring.py',
    'Scripts/StructTrain/TimeLearner/model_identity.py', 'Scripts/StructTrain/TimeLearner/native_evidence.py')
TOOLS = (SCRIPTS + 'Run-Server15NativeGate.py', SCRIPTS + 'shared_m4_runtime_contract.py',
         SCRIPTS + 'Run-Server15SharedM4Reader.py', SCRIPTS + 'shared_m4_group_admission.py', *READER_DEPENDENCIES)
ARTIFACT_PROOF = dict(bytes=9238, sha256='c1bd938bce20e1aba2c92d6b21cee46016f1a75606b6e22277b511dfd3878ff3')
ARTIFACT_OWNER = dict(bytes=1394, sha256='6773441ff848fc6cf92fc79df796e8b42f87564511f9a1813b6448a6e0b3b318')
READER_PROOF = dict(bytes=2178, sha256='8d12934bd34a9aba6dfbda7c11a9f15cce99f708d5e4f492d9591c890b4cb247')


def need(value, reason):
    if not value:
        raise ValueError('shared_m4_runtime_' + reason)


def read(path):
    path = Path(path); need(0 < path.stat().st_size <= 1024**2, 'metadata_size')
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
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def ids():
    return ['span' + str(s) + '_' + n + '_r' + str(r) + '_' + m
            for s in (25, 50, 100, 200, 480) for n in ('ns', 'rs') for r in (2, 4, 8, 16) for m in ('relative', 'uniform')]


def native_id(condition_id):
    need(condition_id in ids(), 'condition_id')
    return 'SharedM4/AxoneArborSharedM4Check.CapturesEveryM4TrialWithActualNsOrRsAndFreshLiveReadout/' + condition_id


def selection(value, *, wall_seconds, memory_bytes, partition, case_id):
    need(value['kind'] == KIND and value['schema_version'] == 1 and partition == 'all', 'execution_scope')
    need(value['expected_test_ids'] == [native_id(i) for i in ids()], 'complete_original_eighty')
    need(case_id in value['expected_test_ids'], 'one_exact_condition_required')
    need(wall_seconds == value['maximum_wall_seconds'] == 86400 and
         memory_bytes == value['maximum_memory_bytes'] == NATIVE_MEMORY and value['group_resource_profile'] == PROFILE, 'per_condition_limits')
    return case_id.rsplit('/', 1)[1]


def control_admission(source, control):
    import importlib.util
    from Scripts.StructTrain.AxoneTimeLearner.main_group_admission import verify_control
    path = DATA / 'Seals/native-group-control-2d04abb4-analysis-01/pointer.archive.json'
    need(type(control) is dict and set(control) == {'pointer'} and control['pointer'] == record(path), 'exact_new_control_pointer')
    spec = importlib.util.spec_from_file_location('shared_m4_resource_control_seal',
        Path(source) / (SCRIPTS + 'Seal-Server15Attempt.py'))
    seal = importlib.util.module_from_spec(spec); spec.loader.exec_module(seal)
    return verify_control(DATA, source, COMPILED_ROOT, seal, path)


def slot_runtime(data, condition_id):
    need(condition_id in ids(), 'slot_condition')
    return Path(data) / 'Runtime/2d04abb4-shared-m4-slots-v1' / condition_id


def contract(source, tools, control=None):
    source = Path(source)
    need(type(tools) is dict and set(tools) == {'root_commit', 'records'} and
         re.fullmatch('[0-9a-f]{40}', tools['root_commit']) is not None, 'tools_commit')
    need([r['workspace_path'] for r in tools['records']] == list(TOOLS) and all(set(r) ==
         {'workspace_path', 'canonical_lf_bytes', 'canonical_lf_sha256'} and type(r['canonical_lf_bytes']) is int and
         r['canonical_lf_bytes'] > 0 and re.fullmatch('[0-9a-f]{64}', r['canonical_lf_sha256']) for r in tools['records']), 'tools_records')
    index = read(source / INDEX)
    need(index['kind'] == 'axone_shared_m4_engineering_index' and len(index['conditions']) == 80, 'original_index')
    names = [INDEX, BUILD_PROTOCOL, 'Tests/Integration/Libraries/CMakeLists.txt',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp', 'Tests/Integration/Support/AxoneArborSharedM4Checks.inc']
    conditions = {}
    for row, identity in zip(index['conditions'], ids()):
        name = BASE + 'P8/shared-m4-physical-v1/' + identity + '.json'
        need(row == source_record(source, name), 'original_condition_bytes')
        c = read(source / name)
        need(c['id'] == identity and c['kind'] == 'axone_shared_m4_engineering_condition' and
             c['M'] == 4 and c['frequency_hz'] == 20000 and c['end_tick'] == 30000 and
             c['maximum_wall_seconds'] == 86400 and c['maximum_memory_bytes'] == c['maximum_primary_bytes'] == 8 * 1024**3,
             'original_condition_scope')
        need(c['private_training_performed'] is c['independent_Cal_Test_performed'] is c['classification_attested'] is
             c['full_P8_accepted'] is c['axonal_synapses_trained'] is False, 'engineering_not_science')
        corpus_name = BASE + 'P6/main-inputs-v1/span' + str(c['span_ms']) + '_f20000.json'
        need(c['source_corpus_record'] == source_record(source, corpus_name), 'original_source_bytes')
        names.append(name)
        if corpus_name not in names: names.append(corpus_name)
        conditions[identity] = row
    built = read(source / BUILD_PROTOCOL)
    expected = [native_id(i) for i in ids()]
    need(built['new_M4_inventory_count'] == 80 and built['required_linked_inventory_count'] == 296 and
         built['expected_test_ids'][-80:] == expected, 'compiled_eighty_inventory')
    qualified_control = control_admission(source, control) if control is not None else None
    return dict(kind=KIND, schema_version=1, protocol_id='P8-shared-m4-runtime-v3', runtime_execution_allowed=control is not None,
        compiled_root_commit=COMPILED_ROOT, metadata_tools=tools, test_target='Test_PulseLib_StorageComponents',
        expected_test_ids=expected, condition_records=conditions, source_records=[source_record(source, n) for n in names],
        maximum_wall_seconds=86400, maximum_memory_bytes=NATIVE_MEMORY, maximum_expected_primary_bytes=8 * 1024**3,
        maximum_simultaneous_conditions=10, group_execution_allowed=True, group_resource_profile=PROFILE,
        control_admission=control, verified_control=qualified_control, group_slot_required=True,
        outer_memory_bytes=OUTER_MEMORY, outer_maximum_processes=32, outer_wall_seconds=87000,
        one_exact_condition_required=True, permanent_primary_claim_required=True,
        whole_packet_on_every_branch=True, normalization_parameter_location='receiving_neuron',
        axonal_mutation_parameter='DelayTime', independent_reader_required=True,
        reader=dict(entry=SCRIPTS + 'Run-Server15SharedM4Reader.py', memory_bytes=2 * 1024**3,
                    wall_seconds=21600, maximum_processes=16),
        classification_attested=False, independent_Cal_Test_performed=False, full_P8_accepted=False,
        old_native175_repeated=False, old_native195_repeated=False, old_native216_repeated=False)


def admit_source(value, source, producer):
    need(git(source, 'rev-parse', 'HEAD').decode().strip() == COMPILED_ROOT, 'compiled_source')
    need(value == contract(source, value.get('metadata_tools'), value.get('control_admission')), 'recipe_changed')
    tools = value['metadata_tools']; root = Path(producer).resolve(strict=True).parents[3]
    need(git(CACHE, 'rev-parse', tools['root_commit'] + ':Bin').decode().strip() == TOOLS_BIN, 'tools_bin_gitlink')
    for row in tools['records']:
        name = row['workspace_path']; path = root / name
        need(source_record(root, name) == row and path.read_bytes().replace(b'\r\n', b'\n') ==
             git(CACHE, 'show', tools['root_commit'] + ':' + name), 'unpublished_or_changed_tool')
    return dict(compiled_root_commit=COMPILED_ROOT, metadata_tools=tools, gate_producer=record(producer),
                contract_helper=record(root / (SCRIPTS + 'shared_m4_runtime_contract.py')))


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def inventory(root):
    result = {}
    for p in sorted(Path(root).rglob('*')):
        need(not p.is_symlink() and not p.is_junction(), 'runtime_reparse')
        if p.is_file(): result[p.relative_to(root).as_posix()] = raw_record(p)
    return result


def artifacts(source, *, data, runtime, cache, tools_root, condition_id=None):
    data = Path(data)
    path = data / 'Reviews/shared-m4-artifacts283-01/verification.json'
    owner_path = CONTROL / 'shared-m4-artifacts283-owner-01/result.json'
    need(raw_record(path) == ARTIFACT_PROOF and raw_record(owner_path) == ARTIFACT_OWNER, 'closed_artifact_proof_changed')
    proof, owner = read(path), read(owner_path)
    need(proof['finished'] and proof['complete'] and proof['compiled_root'] == COMPILED_ROOT and
         proof['linked_required_inventory'] == 296 and proof['new_M4_declarations'] == 80 and
         owner['finished'] and owner['complete'] and natural(owner['owned_job']) and
         owner['verification'] == record(path), 'closed_artifact_admission')
    allowed = [(data / 'Runtime' / PROJECTION_NAME).resolve()]
    if condition_id is not None: allowed.append(slot_runtime(data, condition_id).resolve())
    need(Path(runtime).resolve() in allowed and
         inventory(runtime) == proof['runtime_files'], 'projection_changed')
    need(Path(cache).resolve() == (Path(r'C:\Projects\nmsdk-axone-builds') / BUILD_NAME / 'CMakeCache.txt').resolve(), 'wrong_cache')
    for row in proof['evidence']:
        need(raw_record(row['path']) == {k: row[k] for k in ('bytes', 'sha256')}, 'closed_build_evidence_changed')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(Path(source)) == proof['source_closure'], 'compiled_closure_changed')
    reader_path = data / 'Reviews/shared-m4-reader283-source-01/verification.json'
    need(raw_record(reader_path) == READER_PROOF, 'reader_source_proof_changed')
    reader = read(reader_path)
    reader_owner = read(CONTROL / 'shared-m4-reader283-owner-01/result.json')
    need(reader['finished'] and reader['complete'] and reader['source_tests'] == dict(tests_run=39, failures=0, errors=0, skipped=0) and
         reader_owner['finished'] and reader_owner['complete'] and natural(reader_owner['owned_job']) and
         reader_owner['verification'] == reader, 'reader_not_qualified')
    rows = {r['path']: {k: r[k] for k in ('bytes', 'sha256')} for r in reader['source_records']}
    for name in READER_DEPENDENCIES:
        need(raw_record(Path(tools_root) / name) == rows[name], 'qualified_reader_dependency_changed')
    return dict(artifact_proof=record(path), artifact_owner=record(owner_path), reader_source_proof=record(reader_path),
                runtime_files=proof['runtime_files'], source_closure=proof['source_closure'], cache=record(cache))


def claim_value(value, condition_id):
    need(condition_id in ids(), 'claim_condition')
    return dict(kind='axone_shared_m4_primary_claim', schema_version=1, compiled_root=COMPILED_ROOT,
        protocol_id=value['protocol_id'], condition_id=condition_id, condition_record=value['condition_records'][condition_id],
        native_test_id=native_id(condition_id), attempt_id='shared-m4-' + condition_id.replace('_', '-') + '-01',
        expiry_releases_claim=False, metadata_change_releases_claim=False, automatic_native_retry=False)


def claim_path(condition_id, registry=CLAIMS):
    need(condition_id in ids(), 'claim_condition')
    base = Path(registry).resolve(strict=True)
    need(not Path(registry).is_symlink() and not Path(registry).is_junction(), 'claim_registry_reparse')
    return base / condition_id / 'claim.json'


def acquire_claim(value, condition_id, registry=CLAIMS):
    path = claim_path(condition_id, registry); path.parent.mkdir(exist_ok=False)
    with path.open('xb') as f:
        f.write((json.dumps(claim_value(value, condition_id), indent=2) + '\n').encode()); f.flush(); os.fsync(f.fileno())
    return path


def verify_claim(value, condition_id, registry=CLAIMS):
    path = claim_path(condition_id, registry)
    need(not path.parent.is_symlink() and not path.parent.is_junction() and not path.is_symlink() and
         read(path) == claim_value(value, condition_id), 'original_primary_claim')
    consumed = path.with_name('native-start-authorized.json')
    if consumed.exists():
        receipt = read(consumed)
        need(receipt['gate_pid'] == os.getpid() and receipt['condition_id'] == condition_id and
             receipt['claim_record'] == raw_record(path), 'native_already_consumed_by_another_gate')
    return record(path)


def consume_primary(value, condition_id, output, registry=CLAIMS, data_root=DATA):
    original = verify_claim(value, condition_id, registry)
    path = claim_path(condition_id, registry)
    expected = Path(data_root) / 'NativeChecks' / claim_value(value, condition_id)['attempt_id']
    need(Path(output).resolve() == expected.resolve(), 'claim_output_attempt')
    if Path(registry).resolve() == CLAIMS.resolve(): capacity_claim(condition_id)
    receipt = dict(kind='axone_shared_m4_native_start_authorization', gate_pid=os.getpid(), condition_id=condition_id,
                   claim_record=raw_record(path), actual_model_execution_attested=False)
    with path.with_name('native-start-authorized.json').open('xb') as f:
        f.write((json.dumps(receipt, indent=2) + '\n').encode()); f.flush(); os.fsync(f.fileno())
    return dict(primary_claim=original, consumption=receipt)


def capacity_claim(condition_id, *, claims_registry=CLAIMS, capacity_registry=CAPACITY, expected_data_root=DATA):
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    declaration = claim_path(condition_id, claims_registry).with_name('capacity.json')
    value = read(declaration); original = Path(value['path']); ticket = original.resolve(strict=True)
    need(not Path(capacity_registry).is_symlink() and not Path(capacity_registry).is_junction(), 'quantity_registry_reparse')
    registry = Path(capacity_registry).resolve(strict=True)
    pool = DiskCapacity(registry)
    ticket_root = Path(pool.capability['disk_root']) / 'Reservations/MainDisk'
    need(not original.is_symlink() and ticket.parent == ticket_root.resolve(strict=True) and
         raw_record(ticket) == value['record'], 'quantity_ticket')
    need(pool.capability['storage_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and
         pool.capability['volume_serial'] == 'CC129017' and
         Path(pool.capability['disk_root']).resolve() == Path(expected_data_root).resolve(strict=True), 'quantity_volume')
    admitted = pool.admit(ticket, case_id=condition_id, root_commit=COMPILED_ROOT,
        storage_id=pool.capability['storage_id'], minimum_bytes=8 * 1024**3)
    # Global quantities MUST be validated anew but cannot be part of this
    # condition's immutable before/after identity: other cases change them.
    return dict(kind='axone_shared_m4_quantity_admission', schema_version=1,
        ticket=admitted['ticket'], ticket_record=admitted['ticket_record'],
        capability=record(registry / 'capability.json'), global_quantities_revalidated=True)


def admit_runtime(value, source, producer, *, data, runtime, cache, wall_seconds, memory_bytes, partition, case_id):
    condition_id = selection(value, wall_seconds=wall_seconds, memory_bytes=memory_bytes, partition=partition, case_id=case_id)
    need(value['runtime_execution_allowed'] is True and value['verified_control'] is not None, 'new_1plus10_physical_control_required')
    need(Path(runtime).resolve() == slot_runtime(data, condition_id).resolve(), 'private_group_runtime_required')
    result = admit_source(value, source, producer)
    result.update(artifacts(source, data=data, runtime=runtime, cache=cache, tools_root=Path(producer).resolve().parents[3], condition_id=condition_id))
    result.update(condition_id=condition_id, original_primary_claim=verify_claim(value, condition_id), quantity=capacity_claim(condition_id),
                  independent_reader_required=True, classification_attested=False, full_P8_accepted=False)
    return result


def semantic_flags(admission):
    return dict(axon_cohort_verifier_sha256=admission['contract_helper']['sha256'],
                axon_cohort_tools_commit=admission['metadata_tools']['root_commit'])
