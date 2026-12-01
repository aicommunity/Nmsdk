"""Freeze the published dendritic policy integration and its native admission."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
DESTINATION = BASE+'/protocols/P3-P4-dendritic-policy-v1.json'
TEST_FILES = {
    'Test_PulseLib_BoundedTraining.cpp': 84,
    'Test_PulseLib_CandidateWindowPolicy.cpp': 45,
    'Test_PulseLib_CandidateWindowDeclarations.cpp': 55,
    'Test_PulseLib_CandidateWindowProposalData.cpp': 17,
    'Test_PulseLib_NativeLoadHistory.cpp': 9,
}
COMPOSITE_SUITES = {'NativeCandidateWindowSource6Recognition': 5, 'NativeDeclaredEnvelopeFoundation': 8}


def test_ids():
    ids = []
    for name, expected in TEST_FILES.items():
        text = (ROOT/'Tests/Integration/Libraries'/name).read_text(encoding='utf-8')
        assert not re.search(r'\bTEST_P\(', text)
        pairs = re.findall(r'^\s*TEST(?:_F)?\(\s*(\w+)\s*,\s*(\w+)\s*\)', text, re.M)
        assert len(pairs) == expected, 'policy_source_test_inventory_changed:'+name
        ids.extend(a+'.'+b for a,b in pairs)
    text = (ROOT/'Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp').read_text(encoding='utf-8')
    for suite, expected in COMPOSITE_SUITES.items():
        names = re.findall(r'TEST\(\s*'+suite+r'\s*,\s*(\w+)\s*\)', text)
        assert len(names) == expected, 'policy_composite_inventory_changed:'+suite
        ids.extend(suite+'.'+name for name in names)
    assert len(ids) == len(set(ids)) == 223
    return ids


def source_paths():
    core = 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/'
    names = [*['Tests/Integration/Libraries/'+name for name in TEST_FILES],
        'Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp', 'Tests/Integration/Libraries/CMakeLists.txt',
        'Tests/Integration/Support/ConsoleLikeInit.h', 'Tests/Integration/Support/RecordedClassicModelFixture.h',
        'Tests/Integration/Support/PhysicalArchiveComparison.h',
        *[core+name for name in ('BoundedTraining.cpp', 'CandidateWindowPolicy.cpp', 'CandidateWindowPolicy.h',
            'CandidateWindowContractValidation.cpp', 'CandidateWindowProposalReplay.cpp',
            'CandidateWindowTrainingDeclarations.cpp', 'ConfiguredNativeTraining.cpp',
            'NativeTrainingServiceComposite.cpp', 'NativeCompositeTrainingAttempt.cpp', 'ModelIdentity.cpp')],
        *[SCRIPTS+name for name in ('generate_dendritic_policy_contract.py', 'Analyze-Server15DendriticPolicy.py',
            'Validate-Server15DendriticPolicy.ps1', 'Prepare-Server15DendriticPolicy.py',
            'Run-Server15NativeGate.py', 'Seal-Server15Attempt.py', 'Analyze-Server15NativeProbeCost.py')],
        'Docs/StructTrain/AxoneTimeLearner/DendriticPolicyIntegrationProtocol.ru.md']
    names.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'Scripts/StructTrain/TimeLearner').rglob('*.py')))
    return list(dict.fromkeys(names))


def main():
    records = []
    for name in source_paths():
        raw = (ROOT/name).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw),
                        'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    value = {'kind': 'axone_dendritic_policy_contract', 'schema_version': 1,
        'protocol_id': 'P3-P4-dendritic-policy-v1', 'status': 'declared_before_native_execution',
        'expected_test_ids': test_ids(), 'source_records': records, 'test_target': 'Test_PulseLib_StorageComponents',
        'published_source': {'root': 'b9778a948627173a8ac88a29e18f4041ae10a139',
            'pulse': '0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8',
            'quota_fix': '6823c0a16ced411c2568fb644bf88656cc826bec'},
        'required_foundation_analysis_id': 'foundation-full-6d672d96-01-integration-analysis-01',
        'source_regression_cases': 5, 'native_policy_cases': 8,
        'native_policy_dimensions': {'topologies': ['Classic', 'Branch'], 'frequency_hz': [2000, 20000],
            'normalizations': ['N0', 'N1'], 'M': 4, 'maximum_native_presentations_per_case': 48,
            'fixed_input_parameters': True, 'fresh_reference_inputs': 4,
            'candidate_interval_s': [None, .32], 'first_relative_frame': 1,
            'model_ticks_bound_s': 60, 'source_pulse_width_s': .001},
        'maximum_wall_seconds': 10800, 'maximum_memory_bytes': 4294967296,
        'maximum_expected_primary_bytes': 2*1024**3, 'main_matrix_training_performed': False,
        'classification_evaluated': False, 'native_execution_performed': False, 'scientific_result': None}
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')
    path = ROOT/DESTINATION
    if path.exists() and path.read_bytes().replace(b'\r\n', b'\n') != raw:
        raise FileExistsError('Freeze a new dendritic policy contract version')
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    assert len(raw) <= 1024**2
    print(json.dumps({'native_cases': 223, 'source_files': len(records), 'models_executed': False}))


if __name__ == '__main__':
    main()
