"""Declare reset-preserving binding authority checks and physical regressions."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
DESTINATION = BASE + '/protocols/P8-binding-identity-v1.json'
SUITES = {
    'AxoneLocalPhysicalCheck': ('Test_PulseLib_AxoneLocalTraining.cpp', 8, 'TEST_F'),
    'AxoneLocalTimingRule': ('Test_PulseLib_AxoneLocalTimingRule.cpp', 11, 'TEST'),
    'AxoneManagedTrainingCheck': ('Test_PulseLib_AxoneManagedTraining.cpp', 8, 'TEST_F'),
    'AxoneTimeLearner': ('Test_PulseLib_AxoneTimeLearner.cpp', 13, 'TEST_F'),
    'AxoneReceiverEdit': ('Test_PulseLib_AxoneReceiverEdit.cpp', 8, 'TEST_F'),
    'AxoneNativeProbeCheck': ('Test_PulseLib_AxoneNativeProbe.cpp', 10, 'TEST_F'),
}
RDK_TEST = 'Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp'


def source_paths():
    return [*(f'Tests/Integration/Libraries/{file}' for file, _, _ in SUITES.values()), RDK_TEST,
        'Tests/Integration/Libraries/CMakeLists.txt',
        BASE + '/protocols/P5-local-training-v2.json',
        'Scripts/StructTrain/AxoneTimeLearner/generate_binding_identity_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15BindingIdentity.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15BindingIdentity.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15.ps1',
        *('Rdk/Core/Engine/' + name for name in (
            'UModule.h', 'UModule.cpp', 'UComponent.cpp', 'UContainer.cpp', 'UConnector.cpp', 'UItem.cpp')),
        *('Libraries/Nmsdk-PulseLib/Core/' + name for name in (
            'NNeuronAxoneTimeLearner.h', 'NNeuronAxoneTimeLearner.cpp', 'NAxoneTreeChain.cpp',
            'TimeLearner/ModelIdentity.cpp', 'TimeLearner/AxoneReceiverEdit.cpp',
            'TimeLearner/AxoneLocalTraining.cpp', 'TimeLearner/AxoneManagedTraining.cpp'))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    records, ids = [], []
    for path in source_paths():
        raw = (ROOT/path).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': path, 'canonical_lf_bytes': len(raw),
                        'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
        for suite, (file, count, macro) in SUITES.items():
            if path != 'Tests/Integration/Libraries/' + file:
                continue
            names = re.findall(macro + r'\(\s*' + suite + r',\s*(\w+)\)', raw.decode())
            if len(names) != count:
                raise ValueError('binding_suite_inventory_changed: ' + suite)
            ids.extend(suite + '.' + name for name in names)
        if path == RDK_TEST:
            pairs = re.findall(r'TEST\(\s*(\w+),\s*(\w+)\)', raw.decode())
            if len(pairs) != 16:
                raise ValueError('binding_rdk_inventory_changed')
            ids.extend(suite + '.' + name for suite, name in pairs)
    if len(ids) != len(set(ids)) or len(ids) != 74:
        raise ValueError('binding_inventory_changed')
    value = {'kind': 'axone_binding_identity_contract', 'schema_version': 1,
        'protocol_id': 'P8-binding-identity-v1', 'status': 'source_prepared',
        'test_target': 'Test_PulseLib_StorageComponents', 'expected_test_ids': ids,
        'source_records': records, 'native_execution_performed': False,
        'identity': {'class': 'RDK::UModuleIdentityObservation', 'process_local': True,
            'owns_module': False, 'serialized': False,
            'preserved_by': ['Reset', 'Build', 'Init', 'Calculate', 'diagnostic report', 'no-op owner assignment'],
            'revoked_before': ['Default', 'C++ assignment', 'actual UnInit', 'owner change', 'native detach hooks', 'Free', 'destruction'],
            'not_a_semantic_model_hash': True, 'overflow': 'permanent invalidation'},
        'authority': {'registry': 'existing terminal-delay lease map; no second registry',
            'lease_tokens': ['controller use identity', 'delay use identity'],
            'binding_tokens': ['controller', 'network', 'source driver subtree', 'whole axon subtree', 'whole receiver subtree'],
            'authorized_receiver_rebuild': 'refresh descendants only inside checked bank-edit transaction; receiver root must remain current',
            'stale_release': 'must not remove a lease acquired by another controller',
            'rebind': 'explicit fresh BeginSession required'},
        'regression': {'native_cases': 53, 'new_native_identity_cases': 5,
            'rdk_identity_cases': 7, 'rdk_existing_cases': 9,
            'baseline_native_id': 'local-training-full-ea1789b8-01',
            'baseline_native_manifest_sha256': 'f59c943a1d9a06a86f98747e528463dc51f46d1782d34e19c84f26aa4c6b2972',
            'baseline_analysis_id': 'local-training-full-ea1789b8-01-local-analysis-01',
            'primary_native_artifact_files': 150, 'comparison': 'all 150 old native payload files byte-for-byte'},
        'maximum_wall_seconds': 7200, 'maximum_memory_bytes': 4*1024**3,
        'claim_scope': 'Binding identity and terminal delay authority foundation only. No live attachment, dependency-scoped certificate, shared-source coordinator, new learning result or completed P8.'}
    target = ROOT/DESTINATION
    payload = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    if target.exists() and target.read_bytes() != payload and not args.overwrite:
        raise FileExistsError('publish a new contract version')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    print(json.dumps({'source_cases': len(ids), 'source_files': len(records), 'models_executed': False}))


if __name__ == '__main__':
    main()
