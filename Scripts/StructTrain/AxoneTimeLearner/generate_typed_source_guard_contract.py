"""Freeze source-guard correctness/equivalence checks without running a model."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
PROBE = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
PILOT = 'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp'
IDENTITY = 'Tests/Integration/Libraries/Test_PulseLib_ModelIdentity.cpp'
COMPOSITE = 'Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp'


def source_paths():
    core = 'Libraries/Nmsdk-PulseLib/Core/'
    return [PROBE, PILOT, IDENTITY, COMPOSITE,
            'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
            'Tests/Integration/Support/ConsoleLikeInit.h',
            'Tests/Integration/Libraries/CMakeLists.txt',
            'Scripts/StructTrain/AxoneTimeLearner/generate_typed_source_guard_contract.py',
            'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
            'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15TypedSourceGuard.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
            'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15TypedSourceGuard.ps1',
            *[core + name for name in (
                'TimeLearner/ModelIdentity.h', 'TimeLearner/ModelIdentity.cpp',
                'TimeLearner/AxoneNativeProbe.h', 'TimeLearner/AxoneNativeProbe.cpp',
                'TimeLearner/AxoneNativeReadout.h', 'TimeLearner/AxoneNativeReadout.cpp',
                'TimeLearner/NativeRecognitionTrial.h', 'TimeLearner/NativeRecognitionTrial.cpp',
                'TimeLearner/NativeCalculationPolicy.h', 'TimeLearner/StorageProfiles.cpp',
                'TimeLearner/AxoneNativeModelBuilder.cpp',
                'NPulseGenerator.h', 'NPulseGenerator.cpp', 'NDatasetBase.cpp', 'NDatasetMatrix.cpp')]]


def record(path):
    raw = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
    return {'workspace_path': path, 'canonical_lf_bytes': len(raw),
            'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()}


def test_ids():
    ids = []
    for path, suites in ((PROBE, ('AxoneNativeProbeCheck', 'AxoneReadoutCheck')),
                         (PILOT, ('AxoneManagedBuilderCheck', 'AxoneProbeCostCheck', 'AxoneCalculationLoggingCheck')),
                         (IDENTITY, ('ModelRevisionObserver',)),
                         (COMPOSITE, ('NativeCandidateWindowSource6Recognition',))):
        text = (ROOT / path).read_text(encoding='utf-8')
        for suite in suites:
            ids += [suite + '.' + name for name in re.findall(
                r'TEST(?:_F)?\(' + suite + r',\s*(\w+)\)', text)]
    if len(ids) != 40 or len(set(ids)) != 40:
        raise ValueError(f'closed source-guard inventory changed: {len(ids)}')
    return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    value = {
        'kind': 'axone_typed_source_guard_contract', 'schema_version': 1,
        'protocol_id': f'P2-typed-source-guard-v{args.version}', 'status': 'source_prepared',
        'test_target': 'Test_PulseLib_StorageComponents', 'expected_test_ids': test_ids(),
        'source_records': [record(path) for path in source_paths()],
        'actual_value_checks_every_sample': True, 'guard_skipping': False,
        'deferred_values': ['Frequency', 'Delay'],
        'deferred_value_validation': 'Existing live dataset one-shot checks are mandatory in all three consumers.',
        'source_reset_allowed': True, 'source_owner_reset_allowed': False,
        'parameters': 'All typed parameter values, including diagnostics and coordinates, except the two deferred values; all bindings, masks, property objects, implementation types, registration order, child membership, owner membership, class, frequency and readiness.',
        'full_identity_at_probe_and_readout_boundaries': True,
        'pilot_reference': {'native_attempt': 'managed-m4-pilot-full-ec479435-01',
                            'case': 'span25_c25pf', 'trial': 'probe0', 'prefix_samples': 3001},
        'dendritic_reference': {'native_attempt': 'passive-transfer-full-9db86b41-01',
                               'required_cases': ['ClassicFrozenWholePatternKeepsSourceExactSeparate',
                                                  'BranchFrozenWholePatternKeepsSourceExactSeparate'],
                               'compare': 'Complete original whole-target-trial.json bytes; all analogue samples, actual events, clocks and observation metadata.'},
        'cost_capture': {'tests': ['AxoneProbeCostCheck.PairedTimersPreserveEverySampleAndPhysicalGuard',
                                  'AxoneCalculationLoggingCheck.PropertyDumpPolicyPreservesEverySampleAndPhysicalGuard'],
                         'windows': 12, 'samples_per_window': 3001,
                         'all_raw_csv_bytes_equal_to_accepted_reference': True,
                         'training': False, 'performance_acceptance_threshold': None,
                         'scope': 'Current isolated observations only. An old archived time is not an isolated A/B speedup measurement.'},
        'maximum_wall_seconds': 7200, 'maximum_memory_bytes': 4 * 1024**3,
        'maximum_expected_primary_bytes': 2 * 1024**3,
        'native_execution_performed': False, 'scientific_result': None,
        'limitations': ['Source preparation does not accept this optimization.',
                       'No learning rule, model dynamics, threshold or source pulse assignment is changed.',
                       'The existing ModelRevisionObserver regression suite is mandatory because its internal snapshot is shared.',
                       'A measured full-matrix throughput prediction and independent baseline/candidate timing study remain separate work.']}
    target = ROOT / f'{BASE}/protocols/P2-typed-source-guard-v{args.version}.json'
    payload = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    if target.exists() and target.read_bytes() != payload:
        raise FileExistsError('publish a new source-guard contract version')
    target.write_bytes(payload)
    print(json.dumps({'source_native_cases': len(value['expected_test_ids']), 'models_executed': False}))


if __name__ == '__main__':
    main()
