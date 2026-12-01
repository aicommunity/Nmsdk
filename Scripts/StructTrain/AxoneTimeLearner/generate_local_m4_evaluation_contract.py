"""Declare frozen-model P5/P6 evaluation; a runnable contract needs bound parent data."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
P5 = BASE + '/P5/local-m4-v1'
OUTPUT = BASE + '/P6/local-m4-evaluation-v1'
INPUTS = OUTPUT + '/training-inputs.json'
IDS = ['uniform_managed', 'uniform_teacher_plastic', 'uniform_teacher_frozen', 'uniform_activity_plastic',
       'uniform_activity_frozen', 'hetero_managed', 'hetero_teacher_plastic', 'hetero_teacher_frozen',
       'hetero_activity_plastic', 'hetero_activity_frozen', 'aligned_teacher_frozen']


def freeze(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    target = ROOT / path
    if target.exists() and target.read_bytes().replace(b'\r\n', b'\n') != raw:
        raise FileExistsError('declare a new evaluation version: ' + path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)


def static_inputs():
    return [P5 + '/conditions.json', P5 + '/corpus.json', *[P5 + '/' + name + '.json' for name in IDS]]


def source_paths(bound=False):
    core = 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/'
    return [*static_inputs(), OUTPUT + '/conditions.json', *[OUTPUT + '/' + name + '.json' for name in IDS],
        *([INPUTS] if bound else []), BASE + '/P6/common-inputs-v1/span25_f20000.json',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp',
        'Tests/Integration/Support/AxoneStudyArtifacts.h', 'Tests/Integration/Support/ConsoleLikeInit.h',
        'Tests/Integration/Libraries/CMakeLists.txt',
        'Scripts/StructTrain/AxoneTimeLearner/generate_local_m4_evaluation_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15LocalM4Evaluation.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalM4Evaluation.py',
        'Scripts/StructTrain/AxoneTimeLearner/Replay-Server15LocalM4CalibrationReader.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15LocalM4Evaluation.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_common_input_corpus.py',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Scripts/StructTrain/TimeLearner/model_identity.py',
        'Docs/StructTrain/AxoneTimeLearner/LocalM4EvaluationProtocol.ru.md',
        'Docs/StructTrain/AxoneTimeLearner/LocalM4ComparisonProtocol.ru.md',
        *[core + name for name in ('AxoneRecognitionCapture.cpp', 'AxoneNativeReadout.cpp',
            'NativeRecognitionTrial.cpp', 'AxoneThresholdCalibration.cpp', 'NativeCalibrationProposal.cpp',
            'NativeCalibrationAssessment.cpp', 'NativeThresholdCalibrationTransaction.h',
            'ModelArchive.cpp', 'ModelIdentity.cpp')]]


def condition_files():
    corpus_path = ROOT / P5 / 'corpus.json'
    corpus_sha = hashlib.sha256(corpus_path.read_bytes()).hexdigest()
    manifest = json.loads((ROOT / P5 / 'conditions.json').read_bytes())
    if manifest['condition_paths'] != [P5 + '/' + name + '.json' for name in IDS]:
        raise ValueError('P5 inventory changed')
    for name in IDS:
        prior = ROOT / P5 / (name + '.json')
        case = json.loads(prior.read_bytes())
        freeze(OUTPUT + '/' + name + '.json', {
            'kind': 'axone_local_m4_evaluation_condition', 'schema_version': 1, 'id': name,
            'method': case['method'], 'role': case['role'], 'frequency_hz': 20000, 'end_tick': 30000,
            'data_root': case['data_root'], 'archive_id': case['archive_id'],
            'training_condition_workspace_path': P5 + '/' + name + '.json',
            'training_condition_sha256': hashlib.sha256(prior.read_bytes()).hexdigest(),
            'training_inputs_workspace_path': INPUTS, 'corpus_workspace_path': P5 + '/corpus.json',
            'corpus_sha256': corpus_sha, 'maximum_calibration_presentations': 51,
            'minimum_threshold': 1e-9, 'maximum_threshold': 1.,
            'response_window': {'anchor': 'last_stimulus', 'begin_offset_s': 0., 'end_offset_s': None,
                                'reject_target_outside_window': True},
            'test_windows': 257, 'historical_windows': 8, 'cold_target_replay_windows': 1,
            'evaluate_failed_training_as_diagnostic': True, 'training_attestation_transferred': False,
            'model_execution_performed': False, 'scientific_result': None})
    freeze(OUTPUT + '/conditions.json', {'kind': 'axone_local_m4_evaluation_condition_manifest', 'schema_version': 1,
                                       'condition_paths': [OUTPUT + '/' + name + '.json' for name in IDS],
                                       'requires_bound_training_inputs': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-only', action='store_true')
    args = parser.parse_args()
    condition_files()
    bound = not args.source_only
    inputs = None
    if bound:
        inputs = json.loads((ROOT / INPUTS).read_bytes())
        if (inputs['kind'] != 'axone_local_m4_evaluation_inputs' or inputs['parent_analysis_complete'] is not True
                or [case['id'] for case in inputs['cases']] != IDS):
            raise ValueError('closed audited training inputs must be published before a runnable contract')
    records = []
    for path in source_paths(bound):
        raw = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': path, 'canonical_lf_bytes': len(raw),
                        'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    test_ids = ['AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork']
    test_ids += ['P6LocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/' + name for name in IDS]
    value = {'kind': 'axone_local_m4_evaluation_contract' if bound else 'axone_local_m4_evaluation_source_declaration',
             'schema_version': 1, 'protocol_id': 'P6-local-m4-evaluation-v4' if bound else 'P6-local-m4-evaluation-source-v4',
             'previous_source_protocol_id': 'P6-local-m4-evaluation-source-v3',
             'required_training_protocol_id': 'P5-local-m4-training-v4',
             'status': 'declared_with_audited_training_inputs' if bound else 'awaiting_training_outputs',
             'test_target': 'Test_PulseLib_StorageComponents', 'source_records': records,
             'expected_test_ids': test_ids, 'requires_bound_training_inputs': True,
             'training_inputs_workspace_path': INPUTS, 'model_execution_allowed': bound,
             'condition_networks': 11, 'maximum_calibration_presentations_per_condition': 51,
             'independent_test_windows_per_condition': 257, 'historical_windows_per_condition': 8,
             'cold_target_replays_per_condition': 1, 'maximum_evaluation_windows': 3487,
             'maximum_evaluation_samples': 3487*30001, 'maximum_wall_seconds': 21600,
             'maximum_memory_bytes': 4*1024**3, 'maximum_expected_primary_bytes': 4*1024**3,
             'native_execution_performed': False, 'scientific_result': None,
             'failed_training_kept_as_diagnostic': True,
             'scope': 'Import every frozen P5 outcome, calibrate only on the prospective Cal set, freeze before all new Test and historical rows, then cold replay. No new training or Test-based parameter selection.'}
    if bound:
        value.update(parent_native_manifest_sha256=inputs['native_manifest_sha256'],
                     parent_analysis_manifest_sha256=inputs['analysis_manifest_sha256'])
    filename = 'P6-local-m4-evaluation-v4.json' if bound else 'P6-local-m4-evaluation-source-v4.json'
    freeze(BASE + '/protocols/' + filename, value)
    print(json.dumps({'declared_conditions': 11, 'model_execution_allowed': bound,
                      'maximum_evaluation_windows': 3487, 'models_executed': False}))


if __name__ == '__main__':
    main()
