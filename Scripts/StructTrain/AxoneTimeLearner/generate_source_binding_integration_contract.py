"""Declare joint typed-source/use-identity acceptance without executing a model."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
DESTINATION = BASE + '/protocols/P2-P8-source-binding-integration-v6.json'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
SUITES = {
    'AxoneLocalPhysicalCheck': ('Test_PulseLib_AxoneLocalTraining.cpp', 8),
    'AxoneLocalTimingRule': ('Test_PulseLib_AxoneLocalTimingRule.cpp', 11),
    'AxoneManagedTrainingCheck': ('Test_PulseLib_AxoneManagedTraining.cpp', 8),
    'AxoneTimeLearner': ('Test_PulseLib_AxoneTimeLearner.cpp', 13),
    'AxoneReceiverEdit': ('Test_PulseLib_AxoneReceiverEdit.cpp', 8),
    'AxoneNativeProbeCheck': ('Test_PulseLib_AxoneNativeProbe.cpp', 18),
    'AxoneReadoutCheck': ('Test_PulseLib_AxoneNativeProbe.cpp', 8),
    'AxoneManagedBuilderCheck': ('Test_PulseLib_AxoneManagedPilot.cpp', 2),
    'AxoneProbeCostCheck': ('Test_PulseLib_AxoneManagedPilot.cpp', 1),
    'AxoneCalculationLoggingCheck': ('Test_PulseLib_AxoneManagedPilot.cpp', 1),
    'ModelRevisionObserver': ('Test_PulseLib_ModelIdentity.cpp', 8),
    'NativeCandidateWindowSource6Recognition': ('Test_PulseLib_CompositeTraining.cpp', 5),
}
RDK_TEST = 'Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp'


def source_paths():
    paths = []
    for name in ('generate_typed_source_guard_contract.py', 'generate_binding_identity_contract.py'):
        spec = importlib.util.spec_from_file_location(name.replace('.', '_'), ROOT/SCRIPTS/name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        paths.extend(module.source_paths())
    paths.extend(SCRIPTS + name for name in (
        'generate_source_binding_integration_contract.py', 'Analyze-Server15SourceBindingIntegration.py',
        'Validate-Server15SourceBindingIntegration.ps1'))
    return list(dict.fromkeys(paths))


def test_ids():
    ids = []
    for suite, (file, count) in SUITES.items():
        text = (ROOT/'Tests/Integration/Libraries'/file).read_text(encoding='utf-8')
        names = re.findall(r'TEST(?:_F)?\(\s*' + suite + r',\s*(\w+)\)', text)
        if len(names) != count:
            raise ValueError('joint_suite_inventory_changed:' + suite)
        ids.extend(suite + '.' + name for name in names)
    pairs = re.findall(r'TEST\(\s*(\w+),\s*(\w+)\)', (ROOT/RDK_TEST).read_text(encoding='utf-8'))
    if len(pairs) != 16:
        raise ValueError('joint_rdk_inventory_changed')
    ids.extend(suite + '.' + name for suite, name in pairs)
    if len(ids) != 107 or len(set(ids)) != 107:
        raise ValueError('joint_native_inventory_changed')
    return ids


def main():
    records = []
    for path in source_paths():
        raw = (ROOT/path).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': path, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    value = {'kind': 'axone_source_binding_integration_contract', 'schema_version': 1,
        'protocol_id': 'P2-P8-source-binding-integration-v6', 'status': 'source_prepared',
        'test_target': 'Test_PulseLib_StorageComponents', 'expected_test_ids': test_ids(),
        'source_records': records, 'native_execution_performed': False, 'scientific_result': None,
        'integrates_pending_source_preparations': ['P2-typed-source-guard-v2', 'P8-binding-identity-v1'],
        'previous_protocols': ['P2-P8-source-binding-integration-v1', 'P2-P8-source-binding-integration-v2',
            'P2-P8-source-binding-integration-v3', 'P2-P8-source-binding-integration-v4',
            'P2-P8-source-binding-integration-v5'],
        'previous_attempt': {'root_commit': '83c5047c1c23fc8f9dac850721e5e2b952072064',
            'build_id': 'build-83c5047c-01', 'native_id': 'source-binding-full-83c5047c-01',
            'build_completed': True, 'native_model_started': True,
            'passed_cases': 102, 'failed_cases': 5,
            'failure': 'Five fixture failures: repeated generic UnInit is a real hook; class-image candidate must be detached; deliberate Frequency faults persisted into two subsequent negative windows; a legacy lease test uninitialized the model after acquiring authority.',
            'revision': 'Observe actual hooks and a truly inactive no-op; use a detached factory prototype; restore deliberate faults between windows; finish controller attachment before acquiring a local lease, then check exclusivity across ordinary Reset. No production changes or disabled checks.'},
        'cancelled_repair': {'root_commit': 'a6c55b749340323d4fc6ada3cd3a657715c42a16',
            'protocol_id': 'P2-P8-source-binding-integration-v4', 'preparation_started': True,
            'build_started': False, 'native_model_started': False,
            'reason': 'The fifth failure became known after v4 was frozen; its owned preparation tree was cancelled before compilation.'},
        'unexecuted_source_revision': {'root_commit': '141369b387bd7628290d038e15028354aa55e8c4', 'protocol_id': 'P2-P8-source-binding-integration-v5',
            'build_started': False, 'native_model_started': False,
            'revision': 'Static review preserved the local controller last in native calculation order after attaching the second passive controller.'},
        'actual_value_checks_every_sample': True, 'guard_skipping': False, 'deferred_values': ['Frequency', 'Delay'],
        'source_identity': {'tokens': ['source use identity', 'source driver use identity'],
            'native_source_reset_allowed': True, 'source_uninit_allowed': False,
            'same_address_reuse_allowed': False, 'round_trip_owner_change_allowed': False,
            'rebind': 'explicit Capture at an authorized new observation boundary',
            'same_address_control': 'native storage pool of a dedicated immutable class; old owner lifecycle must remain current; no Calculate'},
        'binding_identity': {'ordinary_reset_preserves_authority': True,
            'owner_and_delay_tokens_in_existing_registry': True,
            'receiver_descendant_refresh': 'only checked bank-edit transaction'},
        'regression': {'baseline_native_id': 'local-training-full-ea1789b8-01',
            'baseline_native_manifest_sha256': 'f59c943a1d9a06a86f98747e528463dc51f46d1782d34e19c84f26aa4c6b2972',
            'baseline_analysis_id': 'local-training-full-ea1789b8-01-local-analysis-01',
            'primary_native_artifact_files': 150, 'comparison': 'all baseline native payloads byte-for-byte; newly declared source-control files are additional'},
        'cost_reference': {'native_id': 'managed-m4-pilot-full-ec479435-01', 'native_cases': 6,
            'windows': 12, 'samples_per_window': 3001, 'all_csv_bytes_equal': True,
            'speedup_claimed': False},
        'recognition_reference': {'native_id': 'passive-transfer-full-9db86b41-01', 'native_cases': 36,
            'methods': ['Classic', 'Branch'], 'compare': 'complete original whole-target-trial.json bytes'},
        'mutation_controls': ['resigned_false_raw_sample', 'false_source_history', 'false_control_status',
            'missing_legacy_file', 'changed_legacy_bytes', 'changed_legacy_hash'],
        'maximum_wall_seconds': 7200, 'maximum_memory_bytes': 4*1024**3,
        'maximum_expected_primary_bytes': 2*1024**3,
        'limitations': ['Joint source preparation is not native acceptance.',
            'Prior standalone source declarations remain unexecuted and are not silently regenerated.',
            'No new scientific learning, classification, multi-recipient P8 or isolated performance claim.']}
    payload = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    path = ROOT/DESTINATION
    if path.exists() and path.read_bytes() != payload:
        raise FileExistsError('publish a new joint contract version')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    print(json.dumps({'source_native_cases': len(value['expected_test_ids']), 'source_files': len(records), 'models_executed': False}))


if __name__ == '__main__':
    main()
