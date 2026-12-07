"""Explicit external metadata for unchanged compiled M4 controls; no dispatcher."""
from copy import deepcopy
from pathlib import PurePosixPath, PureWindowsPath
import re

GIB = 1024**3
ROOT = '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
WORKSPACE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-group-control-2d04abb4-v2/'
REGISTRY = r'C:\Projects\nmsdk-axone-control\native-group-control-2d04abb4-capacity-v2'
PROFILE = 'frozen-sdk-external-m4-control-metadata-v1'
TEST = 'P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
READERS = [SCRIPTS + n for n in (
    'Analyze-Server15NativeGroupControl.py', 'Analyze-Server15LocalFeedbackM4Control.py',
    'Analyze-Server15CanonicalStudy.py', 'Run-Server15NativeGate.py',
    'native_group_admission.py', 'native_group_control_gate.py',
    'windows_group_reservation.py', 'windows_group_coordinator.py',
    'windows_owned_worker.py', 'main_group_admission.py', 'main_capacity.py',
    'Seal-Server15Attempt.py')] + ['Scripts/StructTrain/TimeLearner/' + n for n in (
    'windows_process.py', 'native_gate.py', 'runtime.py')]
LIMITS = dict(maximum_wall_seconds=3600, maximum_memory_bytes=GIB,
    maximum_primary_bytes=2*GIB, maximum_log_bytes=64*1024**2,
    minimum_free_bytes=64*GIB, guard_poll_seconds=1.0)
BASELINE = '688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9'


def need(value, reason):
    if not value: raise ValueError('frozen_m4_metadata_' + reason)


def file_record(value):
    need(type(value) is dict and set(value) == {'bytes', 'sha256'} and
        type(value['bytes']) is int and 0 < value['bytes'] <= 1024**2 and
        type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'file_record')


def records(values):
    need(type(values) is list and 15 <= len(values) <= 10000, 'source_records')
    out = {}
    for row in values:
        need(type(row) is dict and set(row) == {'workspace_path', 'canonical_lf_bytes', 'canonical_lf_sha256'}, 'source_record_schema')
        name = row['workspace_path']; need(type(name) is str, 'source_record_path')
        path = PurePosixPath(name)
        need(name == path.as_posix() and not path.is_absolute() and
            '..' not in path.parts and ':' not in name and '\\' not in name and name not in out, 'source_record_path')
        need(type(row['canonical_lf_bytes']) is int and 0 <= row['canonical_lf_bytes'] <= 256*1024**2 and
            type(row['canonical_lf_sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['canonical_lf_sha256']), 'source_record_digest')
        out[name] = row
    need(set(READERS).issubset(out), 'complete_control_readers')
    return out


def prepare(parent, original_plan, refreshed, capability_record, producer_root, audit_record):
    """Preserve the frozen experiment; rebind all source hashes and a new quota.

    The unchanged v3 Gate/reader contract is retained deliberately. The added
    metadata profile identifies this new recipe; the plan forbids execution
    until a separate qualified external dispatcher is explicitly published.
    """
    need(type(producer_root) is str and re.fullmatch('[0-9a-f]{40}', producer_root), 'producer_root')
    file_record(capability_record); file_record(audit_record)
    need(parent.get('kind') == 'axone_local_m4_observer_control_contract' and
        parent.get('protocol_id') == 'P5-local-m4-observer-control-v3' and
        parent.get('expected_test_ids') == [TEST] and parent.get('span_ms') == 25 and
        parent.get('engineering_smoke_maximum_windows') == 9 and
        parent.get('execution_limits') == LIMITS and parent.get('capacity_case_id') == 'native_group_m4_control', 'original_control')
    need(original_plan.get('kind') == 'axone_native_group_control_plan' and
        type(original_plan.get('parallel_workers')) is int and original_plan['parallel_workers'] == 10 and
        original_plan.get('case_ids') == ['serial_0', *['parallel_'+str(i) for i in range(10)]] and
        original_plan.get('M') == 4 and original_plan.get('frequency_hz') == 20000 and
        original_plan.get('end_tick') == 30000 and original_plan.get('windows_per_case') == 9 and
        original_plan.get('baseline_manifest_sha256') == BASELINE and original_plan.get('execution_limits') == LIMITS,
        'original_plan')
    need(original_plan.get('worker_tree_memory_bytes') == 5*GIB//4 and
        original_plan.get('group_memory_capacity_bytes') == 13*GIB and
        original_plan.get('coordinator_memory_bytes') == GIB//2 and
        original_plan.get('minimum_free_memory_bytes') == 4*GIB and
        original_plan.get('worker_maximum_wall_seconds') == 4200, 'original_group_limits')
    old, new = records(parent['source_records']), records(refreshed)
    need(set(old) == set(new), 'source_inventory_changed')
    inputs = parent.get('external_data_inputs')
    need(type(inputs) is list and len(inputs) == 2 and
        {r['name'] for r in inputs} == {'archive_marker', 'group_control_capacity_policy'}, 'external_inputs')
    need(PureWindowsPath(parent['capacity_policy']['registry_directory']) != PureWindowsPath(REGISTRY), 'old_quota_reuse')
    recipe = deepcopy(parent)
    recipe['source_records'] = deepcopy(refreshed)
    recipe['capacity_policy'] = dict(registry_directory=REGISTRY, capability_record=deepcopy(capability_record))
    capability = next(r for r in recipe['external_data_inputs'] if r['name'] == 'group_control_capacity_policy')
    capability.update(path=str(PureWindowsPath(REGISTRY)/'capability.json'), **capability_record)
    binding = dict(kind=PROFILE, schema_version=1, producer_root_commit=producer_root, compiled_root_commit=ROOT,
        compiled_sdk_unchanged=True, original_audit=deepcopy(audit_record), source_record_count=len(new),
        refreshed_source_paths=[name for name in old if old[name] != new[name]],
        old_reservations_released=False, scientific_parameters_changed=False,
        model_calculations_executed=False, external_dispatcher_required=True)
    recipe['external_metadata_binding'] = binding
    plan = deepcopy(original_plan)
    plan.update(runtime_execution_allowed=False, protocol_workspace_path=WORKSPACE+'protocol.json',
        external_metadata_binding=deepcopy(binding), compiled_source_root=ROOT,
        frozen_sdk_protocol_replaced=False, source_qualification_is_physical_control=False)
    return recipe, plan
