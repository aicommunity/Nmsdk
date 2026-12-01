"""Declare M4 rule comparisons and a prospective corpus; never run a model."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
OUTPUT = BASE + '/P5/local-m4-v1'
COMMON = BASE + '/P6/common-inputs-v1/span25_f20000.json'
CANONICAL = BASE + '/P6/canonical-pilot-v1/span25_c25pf_ns_b128.json'


def freeze(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    target = ROOT / path
    if target.exists() and target.read_bytes().replace(b'\r\n', b'\n') != raw:
        raise FileExistsError('declare a new local-M4 version: ' + path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return path


def conditions():
    out = []
    for state, ticks in (('uniform', [40, 40, 40, 40]), ('hetero', [100, 140, 220, 40])):
        out.append((state + '_managed', 'managed', True, ticks, 0, 128, 'rule_comparison'))
        for mode, method in (('teacher', 'physical_teacher'), ('activity', 'receiver_activity')):
            for label, plastic in (('plastic', True), ('frozen', False)):
                out.append((state + '_' + mode + '_' + label, method, plastic, ticks, 120, 128, 'rule_comparison'))
    out.append(('aligned_teacher_frozen', 'physical_teacher', False, [540, 455, 293, 40], 1, 9, 'prealigned_frozen_control'))
    return out


def input_paths():
    return [COMMON, CANONICAL, BASE + '/P2/historical-patterns/span25ms.json',
            'Scripts/StructTrain/AxoneTimeLearner/generate_common_input_corpus.py']


def source_paths():
    core = 'Libraries/Nmsdk-PulseLib/Core/'
    return [*input_paths(), OUTPUT + '/corpus.json', OUTPUT + '/conditions.json',
            *[OUTPUT + '/' + row[0] + '.json' for row in conditions()],
            'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
            'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp',
            'Tests/Integration/Support/AxoneStudyArtifacts.h', 'Tests/Integration/Support/ConsoleLikeInit.h',
            'Tests/Integration/Libraries/CMakeLists.txt',
            'Scripts/StructTrain/AxoneTimeLearner/generate_local_m4_contract.py',
            'Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15LocalM4Foundation.py',
            'Scripts/StructTrain/AxoneTimeLearner/Read-Server15CanonicalControlParameters.py',
            'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
            'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
            'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15LocalM4Study.ps1',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalM4Study.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalTraining.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalTraining.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
            BASE + '/protocols/P2-P8-foundation-integration-v2.json',
            'Rdk/Core/Engine/UModule.h', 'Rdk/Core/Engine/UModule.cpp',
            core + 'TimeLearner/ModelIdentity.h',
            'Scripts/StructTrain/TimeLearner/native_evidence.py',
            'Docs/StructTrain/AxoneTimeLearner/LocalM4ComparisonProtocol.ru.md',
            'Docs/StructTrain/AxoneTimeLearner/CanonicalControlParameterCorrection-20261130.ru.md',
            'Docs/StructTrain/AxoneTimeLearner/CanonicalControlParameterReadback-20261130.json',
            *[core + name for name in ('NNeuronAxoneTimeLearner.cpp', 'NDatasetMatrix.cpp', 'NDatasetBase.cpp',
                'NPulseGenerator.cpp', 'TimeLearner/AxoneLocalTraining.h', 'TimeLearner/AxoneLocalTraining.cpp',
                'TimeLearner/AxoneLocalTimingRule.h', 'TimeLearner/AxoneLocalTimingRule.cpp',
                'TimeLearner/AxoneManagedTraining.cpp', 'TimeLearner/AxoneNativeProbe.cpp',
                'TimeLearner/AxoneNativeModelBuilder.cpp', 'TimeLearner/AxoneNetworkArchive.h',
                'TimeLearner/AxoneReceiverEdit.cpp', 'TimeLearner/ModelIdentity.cpp',
                'TimeLearner/ModelArchive.cpp')]]


def inputs():
    old = json.loads((ROOT / COMMON).read_bytes())
    base = json.loads((ROOT / CANONICAL).read_bytes())
    path = ROOT / input_paths()[-1]
    spec = importlib.util.spec_from_file_location('local_m4_corpus_sampler', path)
    sampler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sampler)
    excluded = {tuple(row['expected_source_ticks']) for group in
                ('historical_matrix', 'calibration_foils', 'independent_test_foils') for row in old[group]}
    prior_exclusions = len(excluded)
    target = old['target']
    first = target['historical_isi_decimal_s'][0]
    cal, cal_trace = sampler.sample_group(25, 'calibration_foil', 16, 0x4158503500000019,
                                          first, target['expected_source_ticks'], excluded, 40)
    test, test_trace = sampler.sample_group(25, 'test_foil', 256, 0x4158503510000019,
                                            first, target['expected_source_ticks'], excluded, 40)
    for row in cal + test:
        row['id'] = 'p5v1_' + row['id']
    corpus = copy.deepcopy(old)
    corpus.update(kind='axone_local_m4_prospective_corpus', corpus_id='P5-M4-span25-v1',
                  calibration_foils=cal, independent_test_foils=test,
                  sampler={'algorithm': 'splitmix64-unbiased-pair-rejection-v1',
                           'exclude_every_old_common_corpus_tick_vector': True,
                           'old_excluded_vectors': prior_exclusions, 'exclude_calibration_from_test': True,
                           'minimum_new_interval_ticks': 40, 'calibration': cal_trace, 'test': test_trace},
                  prospective_evaluation_only=True, training_may_read_this_corpus=False,
                  native_source_readback_required=True, model_executed=False, scientific_verdict=None)
    freeze(OUTPUT + '/corpus.json', corpus)
    corpus_sha = hashlib.sha256((ROOT / OUTPUT / 'corpus.json').read_bytes()).hexdigest()
    paths = []
    for name, method, plastic, ticks, epochs, maximum, role in conditions():
        value = {'kind': 'axone_local_m4_condition', 'schema_version': 1, 'id': name,
                 'role': role, 'method': method, 'plasticity_enabled': plastic,
                 'initial_delay_ticks': ticks, 'frequency_hz': 20000, 'end_tick': 30000, 'M': 4,
                 'maximum_presentations': maximum, 'learning_presentations': epochs,
                 'maximum_delay_ticks': 12000, 'data_root': base['data_root'], 'archive_id': base['archive_id'],
                 'source_isi_s': target['isi_s'], 'expected_source_ticks': target['expected_source_ticks'],
                 'receiver_reference': base['receiver_reference'], 'axon': base['axon'],
                 'source': base['source'], 'teacher_first_isi_s': .03, 'feedback_delay_s': .002,
                 'rule': {'trace_time_constant_s': .02, 'learning_rate_s': .005,
                          'desired_lead_s': .001, 'declared_feedback_latency_s': .002},
                 'tolerances': {'amplitude_absolute': 0., 'amplitude_relative': .01, 'sync_s': .0001},
                 'receiving_bank_domain': {'synapses': [1], 'resistance_ohm': [86e6]},
                 'normalization_changes_allowed': False,
                 'evaluation_corpus_workspace_path': OUTPUT + '/corpus.json', 'evaluation_corpus_sha256': corpus_sha,
                 'evaluation_separate_from_training': True, 'classification_evaluated': False,
                 'actual_native_execution_performed': False, 'scientific_result': None}
        if role == 'prealigned_frozen_control':
            value['initial_delay_origin'] = 'Accepted canonical Train delays only; not a fresh learned result or a Test-selected setting.'
        paths.append(freeze(OUTPUT + '/' + name + '.json', value))
    freeze(OUTPUT + '/conditions.json', {'kind': 'axone_local_m4_condition_manifest', 'schema_version': 1,
                                       'condition_paths': paths, 'generated_source_only': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs-only', action='store_true')
    args = parser.parse_args()
    inputs()
    if args.inputs_only:
        print(json.dumps({'conditions': 11, 'new_calibration_foils': 16, 'new_test_foils': 256, 'models_executed': False}))
        return
    records = []
    for path in source_paths():
        raw = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': path, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    ids = ['AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork']
    ids += ['P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/' + row[0] for row in conditions()]
    freeze(BASE + '/protocols/P5-local-m4-training-v4.json', {
        'kind': 'axone_local_m4_training_contract', 'schema_version': 1, 'protocol_id': 'P5-local-m4-training-v4',
        'previous_protocol_id': 'P5-local-m4-training-v3',
        'foundation_root_commit': '6d672d96bee3cc0e0ed0d1794a9b192e39e8b386',
        'required_foundation_analysis_id': 'foundation-full-6d672d96-01-integration-analysis-01',
        'revision': 'Correct the unexecuted v3 interpretation: the accepted Train archive has initial and final Ns=1, not 128. Restore the frozen positive control with mandatory fresh Exact; physical conditions and learning rules remain unchanged.',
        'historical_delay_control': {'source_training_initial_synapses': 1, 'source_training_final_synapses': [1, 1, 1, 1],
            'source_training_maximum_synapses': 128, 'source_training_maximum_presentations': 128,
            'current_receiving_synapses': 1, 'positive_control': True, 'fresh_verification_required_for_exact': True,
            'native_manifest_sha256': 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02',
            'learned_archive_raw_sha256': '3ed00efbc6485821fb0ccf05a848744aa59acd4e65d05d12cf20baf3ad5aa5cc',
            'parameter_readback_workspace_path': 'Docs/StructTrain/AxoneTimeLearner/CanonicalControlParameterReadback-20261130.json',
            'parameter_readback_sha256': '48678f052c0d46df1f479a5bb1a2a9b2c3b614d973af72ffe9f88cdfdd9673f0',
            'maximum_presentations': 9, 'frozen_parameters_required': True},
        'status': 'source_prepared', 'test_target': 'Test_PulseLib_StorageComponents', 'expected_test_ids': ids,
        'source_records': records, 'condition_networks': 11, 'managed_conditions': 2,
        'local_comparison_conditions': 8, 'prealigned_frozen_controls': 1,
        'maximum_training_windows': 1289, 'maximum_training_samples': 1289 * 30001,
        'engineering_smoke_maximum_windows': 9, 'engineering_smoke_in_scientific_training_counts': False,
        'maximum_wall_seconds': 21600, 'maximum_memory_bytes': 4 * 1024**3,
        'maximum_expected_primary_bytes': 2 * 1024**3,
        'classification_evaluated': False, 'prospective_evaluation_declared': True,
        'prospective_evaluation_executed_by_this_contract': False, 'scientific_result': None,
        'scope': 'M4 fixed-profile delay-only rule comparison. Preserve every actual event/trace/update and a frozen three-root archive for separate Cal/Test. Not the absolute-1e-5 main matrix.',
        'limits': ['Negative method outcomes are retained; incomplete native capture is an infrastructure failure.',
                   'Calibration/Test and figures require separate accepted execution and review.',
                   'Local rules use actual terminal/feedback edges only; ordinal wave assignment is external verification.']})
    print(json.dumps({'native_cases': len(ids), 'maximum_training_windows': 1289, 'models_executed': False}))


if __name__ == '__main__':
    main()
