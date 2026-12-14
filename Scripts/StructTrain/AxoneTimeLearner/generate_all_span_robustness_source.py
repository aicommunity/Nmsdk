"""Declare P7 inputs on all five historical clocks; execute no neural model."""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path
import socket
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_common_input_corpus import SplitMix64

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
OUTPUT = BASE+'/P7/all-spans-robustness-source-v1'
PROTOCOL = 'P7-all-spans-robustness-source-v1'
SPANS = (25, 50, 100, 200, 480)
LEVELS_BP = (50, 100, 200, 500)
F = 20000
MINIMUM = 40
TAIL = 30000
ENGINEERING_PATH = BASE+'/protocols/P7-long-stream-readout-v2.json'
ENGINEERING_TESTS = ['AxoneReadoutCheck.'+name for name in (
    'ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues',
    'LongWindowsRequireAnExplicitBoundBeforeObserving',
    'CapturesThirtyTwoEventsPastOriginalLimitWithOneReset',
    'CapturesThreeSourceEventsAcrossTwoFrozenLearnedPaths',
    'SilentReceiverIsACompleteObservationWithNoRecognitionClaim',
    'RejectsChangedFrozenReceiverBeforeObservation', 'DetectsPatternMutationDuringReadout',
    'DetectsFrozenAxonEditDuringReadout', 'DetectsMissingTickAndRootReset',
    'IncompleteWindowSinkFailureAndReusedTrialRemainInvalid')]
CODE = ['CMakeLists.txt', 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp',
    'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
    'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LongStreamReadout.py',
    'Scripts/StructTrain/AxoneTimeLearner/main_evaluation_lineage.py',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeReadout.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeReadout.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArchiveLineage.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneRecognitionCapture.cpp']


def need(value, reason):
    if not value:
        raise ValueError(reason)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def projected(isi):
    total = Decimal(0)
    result = []
    for gap in isi:
        total += Decimal(str(gap))
        result.append(int((total*F).to_integral_value(rounding=ROUND_CEILING)))
    return result


def absolute(isi):
    result = []
    total = Decimal(0)
    for gap in isi:
        total += Decimal(str(gap))
        result.append(total)
    return result


def differences(values):
    return [values[0], *(b-a for a, b in zip(values, values[1:]))]


def pattern(identity, isi, role, **extra):
    text = [str(value) for value in isi]
    ticks = projected(text)
    need(ticks and ticks[0] > 0 and all(b > a for a, b in zip(ticks, ticks[1:])), 'P7_nonpositive_or_unordered_event')
    return {'id': identity, 'role': role, 'isi_s': [float(value) for value in text],
        'isi_decimal_s': text, 'expected_source_ticks': ticks,
        'expected_relative_ticks': [tick-ticks[0] for tick in ticks], **extra}


def support_count(relative, radius):
    _, a, b, end = relative
    count = 0
    for x in range(-radius, radius+1):
        if a+x < MINIMUM:
            continue
        low = max(-radius, a+x+MINIMUM-b)
        high = min(radius, end-b-MINIMUM)
        count += max(0, high-low+1)
    return count-1  # The unperturbed physical input is a separate baseline.


def shuffled(values, rng):
    values = list(values)
    for index in range(len(values)-1, 0, -1):
        other = rng.below(index+1)
        values[index], values[other] = values[other], values[index]
    return values


def jitter(span, target, bp):
    relative = target['expected_relative_ticks']
    radius = span*F*bp//10000000
    available = support_count(relative, radius)
    need(available > 0, 'P7_empty_jitter_support')
    wanted = min(100, available)
    seed = 0x4158503700000000+span*1000+bp
    rng = SplitMix64(seed)
    rows = []
    seen = set()
    rejects = Counter(nominal=0, minimum_interval=0, duplicate=0)
    attempts = 0
    while len(rows) < wanted:
        attempts += 1
        need(attempts <= 1000000, 'P7_jitter_attempt_limit')
        x, y = (int(rng.below(2*radius+1))-radius for _ in range(2))
        if (x, y) == (0, 0):
            rejects['nominal'] += 1
            continue
        points = [0, relative[1]+x, relative[2]+y, relative[3]]
        if any(b-a < MINIMUM for a, b in zip(points, points[1:])):
            rejects['minimum_interval'] += 1
            continue
        if (x, y) in seen:
            rejects['duplicate'] += 1
            continue
        seen.add((x, y))
        # Same dt projection as the P6 corpus. The raw historical baseline is
        # retained separately; derived stimuli preserve its observed endpoints.
        isi = [Decimal(target['historical_isi_decimal_s'][0]),
            *(Decimal(b-a)/F for a, b in zip(points, points[1:]))]
        row = pattern(f'span{span}_jitter_bp{bp}_{len(rows):03d}', isi,
            'declared_positive_jitter', offsets_ticks=[x, y])
        need(row['expected_relative_ticks'] == points, 'P7_jitter_tick_projection')
        rows.append(row)
    sampler_draws = rng.draws
    indices = []
    while len(indices) < 100:
        indices.extend(shuffled(range(wanted), rng)[:100-len(indices)])
    return {'basis_points_of_span': bp, 'radius_ticks': radius,
        'available_non_nominal_physical_patterns': available, 'unique_pattern_count': wanted,
        'presentation_count': 100, 'variants': rows, 'presentation_variant_indices': indices,
        'variant_multiplicities': [indices.count(i) for i in range(wanted)],
        'sampling': {'algorithm': 'SplitMix64-uniform-pair-rejection-v1',
            'seed_decimal': str(seed), 'attempts': attempts, 'pair_sampler_rng_draws': sampler_draws,
            'total_rng_draws_including_balanced_presentation_order': rng.draws,
            'rejections': dict(rejects), 'repeat_policy': 'shuffled complete cycles, then shuffled prefix',
            'repeated_presentations_are_independent_samples': False}}


def interventions(span, target):
    isi = [Decimal(value) for value in target['historical_isi_decimal_s']]
    times = absolute(isi)
    end = target['expected_source_ticks'][-1]
    result = []
    def add(name, values, role='causal_intervention_no_class_label', **extra):
        result.append(pattern(f'span{span}_{name}', values, role,
            intended_original_target_end_tick=end, observed_pattern_end_tick=projected(values)[-1], **extra))
    for count in (1, 2, 3):
        add('prefix'+str(count), isi[:count], retained_original_pulse_indices=list(range(count)))
    for removed in range(4):
        retained = [i for i in range(4) if i != removed]
        add('drop'+str(removed), differences([times[i] for i in retained]),
            retained_original_pulse_indices=retained, removed_original_pulse_index=removed)
    old = target['expected_source_ticks']
    candidates = [old[0]-MINIMUM, *((a+b)//2 for a, b in zip(old, old[1:])), old[-1]+MINIMUM]
    for index, tick in enumerate(candidates):
        if tick <= 0:
            continue
        ticks = sorted([*old, tick])
        if any(b-a < MINIMUM for a, b in zip(ticks, ticks[1:])):
            continue
        add('insert'+str(index), differences(sorted([*times, Decimal(tick)/F])), inserted_expected_tick=tick)
    for index in (1, 2, 3):
        delta = max(1, (old[index]-old[index-1])*5//100)
        for sign in (-1, 1):
            values = list(isi)
            values[index] += Decimal(sign*delta)/F
            add('interval'+str(index)+('_minus' if sign < 0 else '_plus'), values,
                changed_isi_index=index, delta_ticks=sign*delta,
                subsequent_pulses_shift_with_changed_interval=True)
    for shift in (200, 1000, 2000):
        values = list(isi)
        values[0] += Decimal(shift)/F
        add('shift'+str(shift), values, 'declared_positive_common_time_shift', common_shift_ticks=shift)
    return result


def stream(span, matrix, rotation, reset, gap):
    order = matrix[rotation:]+matrix[:rotation]
    source = []
    blocks = []
    for index, row in enumerate(order):
        original = [Decimal(value) for value in row['historical_isi_decimal_s']]
        source.extend(original if not index else [Decimal(gap)/F, *original[1:]])
        times = absolute(source)[-4:]
        expected = projected(source)[-4:]
        start = expected[0]-row['expected_source_ticks'][0]
        # Reset occurs on the same grid. Only the first pause is adjusted to
        # preserve every absolute source event of the continuous condition.
        local_isi = [times[0]-Decimal(start)/F, *original[1:]]
        local_ticks = projected(local_isi)
        need([start+tick for tick in local_ticks] == expected, 'P7_reset_changes_stimulus_ticks')
        blocks.append({'historical_pattern_id': row['id'], 'role': row['role'],
            'expected_absolute_source_ticks': expected, 'pattern_complete_tick': expected[-1],
            'frozen_P6_response_begin_tick': expected[-1], 'frozen_P6_response_end_tick': start+30000,
            'early_source_interval_begin_tick': expected[0],
            'reset_before_block_at_tick': start, 'source_isi_s_after_reset': [float(x) for x in local_isi],
            'source_isi_decimal_s_after_reset': [str(x) for x in local_isi],
            'expected_source_ticks_after_reset': local_ticks})
    end = projected(source)[-1]+TAIL
    for index, block in enumerate(blocks):
        block['reset_capture_end_tick'] = blocks[index+1]['reset_before_block_at_tick']-1 if index < 7 else end
    need(end+1 <= 1000001, 'P7_stream_exceeds_explicit_hard_cap')
    return {'id': f'span{span}_rotation{rotation}_'+('reset' if reset else 'continuous')+'_gap'+str(gap),
        'cyclic_rotation': rotation, 'reset_before_each_pattern': reset,
        'root_reset_count': 8 if reset else 1, 'last_to_first_gap_ticks': gap,
        'source_isi_s': [float(value) for value in source], 'source_isi_decimal_s': [str(value) for value in source],
        'expected_source_ticks': projected(source), 'blocks': blocks, 'source_event_count': 32,
        'end_tick': end, 'post_last_source_tail_ticks': TAIL,
        'maximum_samples': end+1, 'root_windows': 8 if reset else 1,
        'separate_block_reset_patterns_required': reset,
        'same_absolute_source_events_in_both_reset_conditions': True,
        'continuous_source_is_one_ordinary_generator_burst': True,
        'one_output_event_may_satisfy_multiple_targets': False}


def inputs():
    return [BASE+f'/P6/main-inputs-v1/span{span}_f20000.json' for span in SPANS]


def generate(source, output):
    files = {}
    records = []
    for span, name in zip(SPANS, inputs()):
        raw = (source/name).read_bytes()
        corpus = json.loads(raw)
        need(corpus['nominal_span_ms'] == span and corpus['frequency_hz'] == F and corpus['M'] == 4,
            'P7_historical_corpus_profile')
        need(corpus['sampler']['minimum_interval_ticks'] == MINIMUM, 'P7_minimum_interval_not_shared_with_P6')
        matrix = corpus['historical_matrix']
        target = corpus['target']
        need(len(matrix) == 8 and target == matrix[0], 'P7_historical_matrix_order')
        for row in matrix:
            need(projected(row['historical_isi_decimal_s']) == row['expected_source_ticks'], 'P7_historical_tick_mismatch')
            need([float(x) for x in row['historical_isi_decimal_s']] == row['isi_s'], 'P7_historical_float_mismatch')
        jitter_sets = [jitter(span, target, bp) for bp in LEVELS_BP]
        controls = interventions(span, target)
        streams = [stream(span, matrix, rotation, reset, gap)
            for rotation in range(8) for reset in (False, True) for gap in (1000, 30000, 60000)]
        value = {'kind': 'axone_all_spans_robustness_source_corpus', 'schema_version': 1,
            'protocol_id': PROTOCOL, 'span_ms': span, 'frequency_hz': F, 'M': 4,
            'runtime_execution_allowed': False, 'models_executed': False, 'scientific_result': None,
            'parent_corpus_record': {'workspace_path': name, 'bytes': len(raw), 'sha256': sha(raw)},
            'nominal_target_exact': deepcopy(target), 'historical_matrix_exact': deepcopy(matrix),
            'minimum_interval_ticks_for_new_patterns': MINIMUM,
            'historical_intervals_are_not_silently_filtered': True,
            'jitter_endpoint_policy': 'preserve observed first and last ticks; P6-style internal integer-grid construction',
            'raw_nominal_target_is_separate_from_grid_derived_patterns': True,
            'jitter': jitter_sets, 'causal_interventions': controls,
            'single_pattern_end_tick': 30000, 'continuous_streams': streams,
            'single_pattern_presentations_per_frozen_model': 1+400+len(controls),
            'stream_conditions_per_frozen_model': 48,
            'stream_pattern_presentations_per_frozen_model': 384,
            'continuous_and_reset_root_windows_per_frozen_model': sum(row['root_windows'] for row in streams),
            'stream_response_rule': 'P6 last-stimulus to original 1.5 s presentation-window end, projected onto absolute ticks; overlapping eligible blocks are ambiguous, never assigned twice.',
            'freeze_rule': 'Import one actual P5/P4 trained or explicitly diagnostic outcome and its P6-selected threshold; no training or threshold selection here.',
            'runtime_requirements': ['Actual accepted source-event coverage for every derived stimulus.',
                'One sealed and independently audited training parent and its independently audited P6 outcome.',
                'Independent explicit memory, disk and execution admission; source corpus does not authorize a native launch.',
                'Record full stream, reset boundaries and tail; classify early, post-completion and ambiguous events separately.']}
        path = OUTPUT+f'/span{span}_f20000.json'
        files[path] = encoded(value)
        records.append({'span_ms': span, 'workspace_path': path, 'bytes': len(files[path]), 'sha256': sha(files[path]),
            'jitter_unique_counts': [row['unique_pattern_count'] for row in jitter_sets],
            'single_pattern_presentations_per_frozen_model': value['single_pattern_presentations_per_frozen_model'],
            'longest_stream_end_tick': max(row['end_tick'] for row in streams)})
    manifest = {'kind': 'axone_all_spans_robustness_source_contract', 'schema_version': 1,
        'protocol_id': PROTOCOL, 'runtime_execution_allowed': False, 'models_executed': False,
        'scientific_result': None, 'spans_ms': list(SPANS), 'frequency_hz': F, 'corpora': records,
        'jitter_presentations_per_level': 100, 'jitter_levels_basis_points': list(LEVELS_BP),
        'finite_grid_exception': '25 ms / 50 bp: all 24 non-nominal physical inputs, balanced 100 presentations; repeats are not independent.',
        'source_kind': 'NDatasetMatrix/NPulseGeneratorTransit',
        'new_dendritic_training_or_cross_method_comparison': False,
        'source_preparation_is_not_native_admission_or_P7_completion': True}
    files[OUTPUT+'/manifest.json'] = encoded(manifest)
    records = []
    for name in CODE:
        raw = (source/name).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': sha(raw)})
    files[ENGINEERING_PATH] = encoded({'kind': 'axone_long_stream_readout_contract', 'schema_version': 1,
        'protocol_id': 'P7-long-stream-readout-v2', 'test_target': 'Test_PulseLib_StorageComponents',
        'runtime_execution_allowed': True, 'expected_test_ids': ENGINEERING_TESTS,
        'source_records': records, 'maximum_wall_seconds': 1800, 'maximum_memory_bytes': 4294967296,
        'maximum_expected_primary_bytes': 536870912, 'native_execution_performed': False,
        'scientific_result': None, 'training': False, 'classification': False,
        'long_stream': {'source_event_count': 32, 'frequency_hz': 20000, 'end_tick': 527000,
            'maximum_samples': 527001, 'reset_during_capture': False, 'learned_paths': 2},
        'claim_scope': 'Readout engineering and regression only; no new training, calibrated classifier or full P7 result.'})
    for name, raw in files.items():
        need(len(raw) <= 1024**2, 'P7_source_file_exceeds_1MiB')
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            need(path.read_bytes() == raw, 'P7_frozen_source_changed')
        else:
            path.write_bytes(raw)
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--output-root', type=Path, required=True)
    args = p.parse_args()
    need(socket.gethostname().upper() == 'AQUA3060', 'P7_source_processing_requires_server15')
    files = generate(args.source_root, args.output_root)
    print(json.dumps({'source_files': len(files), 'models_executed': False}))


if __name__ == '__main__':
    main()
