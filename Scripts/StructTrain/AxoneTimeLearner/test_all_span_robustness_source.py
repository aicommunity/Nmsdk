"""Independent invariants for the declared P7 data; no native PASS is created."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import math
import struct

F = 20000


def need(value, reason):
    if not value:
        raise ValueError(reason)


def ticks(isi):
    total = Decimal(0)
    result = []
    for value in isi:
        total += Decimal(str(value))
        result.append(math.ceil(total*F))
    return result


def bits(values):
    return b''.join(struct.pack('>d', value) for value in values)


def audit(corpus, original):
    need(corpus['runtime_execution_allowed'] is False and corpus['models_executed'] is False
        and corpus['scientific_result'] is None, 'P7_source_is_not_a_run')
    target = original['target']
    need(corpus['nominal_target_exact'] == target and corpus['historical_matrix_exact'] == original['historical_matrix'],
        'P7_changed_historical_data')
    need(bits(corpus['nominal_target_exact']['isi_s']) == bits(target['isi_s']), 'P7_changed_historical_binary64')
    span = original['nominal_span_ms']
    need(corpus['span_ms'] == span and corpus['frequency_hz'] == F and len(corpus['jitter']) == 4, 'P7_span_profile')
    for level, bp in zip(corpus['jitter'], (50, 100, 200, 500)):
        radius = span*F*bp//10000000
        # In these twenty declared rectangles even the most extreme candidate
        # obeys the 40-tick minimum. Count the physical support in closed form.
        relative = target['expected_relative_ticks']
        need(relative[1]-radius >= 40 and relative[2]-relative[1]-2*radius >= 40
            and relative[3]-relative[2]-radius >= 40, 'P7_support_rectangle_clipped')
        available = (2*radius+1)**2-1
        count = min(100, available)
        need(level['basis_points_of_span'] == bp and level['radius_ticks'] == radius
            and level['available_non_nominal_physical_patterns'] == available
            and level['unique_pattern_count'] == len(level['variants']) == count, 'P7_jitter_support_count')
        physical = set()
        offsets = set()
        for row in level['variants']:
            actual = ticks(row['isi_decimal_s'])
            need(actual == row['expected_source_ticks'] and row['role'] == 'declared_positive_jitter', 'P7_jitter_tick_or_role')
            need(actual[0] == target['expected_source_ticks'][0] and actual[-1] == target['expected_source_ticks'][-1],
                'P7_jitter_moved_endpoint')
            delta = tuple(actual[i]-target['expected_source_ticks'][i] for i in (1, 2))
            need(delta != (0, 0) and list(delta) == row['offsets_ticks'] and all(abs(x) <= radius for x in delta),
                'P7_jitter_outside_radius_or_nominal')
            need(all(b-a >= 40 for a, b in zip(actual, actual[1:])), 'P7_jitter_minimum_interval')
            need(bits(row['isi_s']) == bits([float(x) for x in row['isi_decimal_s']]), 'P7_jitter_float_encoding')
            physical.add(tuple(actual));offsets.add(delta)
        need(len(physical) == len(offsets) == count, 'P7_duplicate_physical_variant')
        if available < 100:
            complete = {(x, y) for x in range(-radius, radius+1) for y in range(-radius, radius+1) if (x, y) != (0, 0)}
            need(offsets == complete, 'P7_missing_finite_support')
        indices = level['presentation_variant_indices']
        need(len(indices) == level['presentation_count'] == 100 and all(type(i) is int and 0 <= i < count for i in indices),
            'P7_missing_presentations')
        multiplicity = Counter(indices)
        counts = [multiplicity[i] for i in range(count)]
        need(counts == level['variant_multiplicities'] and max(counts)-min(counts) <= 1, 'P7_unbalanced_repeats')
        need(level['sampling']['repeated_presentations_are_independent_samples'] is False, 'P7_pseudoreplication')
        rejects = level['sampling']['rejections']
        need(level['sampling']['attempts'] == count+sum(rejects.values()), 'P7_sampler_attempt_accounting')
    controls = corpus['causal_interventions']
    need(len({row['id'] for row in controls}) == len(controls), 'P7_duplicate_control')
    for row in controls:
        need(ticks(row['isi_decimal_s']) == row['expected_source_ticks'], 'P7_control_projection')
        if 'retained_original_pulse_indices' in row:
            expected = [target['expected_source_ticks'][i] for i in row['retained_original_pulse_indices']]
            need(row['expected_source_ticks'] == expected, 'P7_drop_or_prefix_shifted_remaining_events')
        if 'inserted_expected_tick' in row:
            need(row['expected_source_ticks'] == sorted([*target['expected_source_ticks'], row['inserted_expected_tick']]),
                'P7_insertion_shifted_original_events')
        if 'common_shift_ticks' in row:
            need(row['expected_source_ticks'] == [x+row['common_shift_ticks'] for x in target['expected_source_ticks']],
                'P7_common_shift_not_applied')
        need(row['intended_original_target_end_tick'] == target['expected_source_ticks'][-1]
            and row['observed_pattern_end_tick'] == row['expected_source_ticks'][-1], 'P7_completion_anchor_missing')
    streams = corpus['continuous_streams']
    need(len(streams) == len({row['id'] for row in streams}) == 48, 'P7_stream_matrix_count')
    need({(row['cyclic_rotation'], row['reset_before_each_pattern'], row['last_to_first_gap_ticks']) for row in streams}
        == {(r, b, g) for r in range(8) for b in (False, True) for g in (1000, 30000, 60000)}, 'P7_stream_factor_coverage')
    for row in streams:
        actual = ticks(row['source_isi_decimal_s'])
        need(actual == row['expected_source_ticks'] and len(actual) == row['source_event_count'] == 32, 'P7_stream_event_coverage')
        need(row['end_tick'] == actual[-1]+30000 and row['maximum_samples'] == row['end_tick']+1 <= 1000001,
            'P7_stream_tail_or_budget')
        need(bits(row['source_isi_s']) == bits([float(x) for x in row['source_isi_decimal_s']]), 'P7_stream_float_encoding')
        need(row['root_reset_count'] == (8 if row['reset_before_each_pattern'] else 1), 'P7_hidden_reset')
        matrix = original['historical_matrix']
        for index, block in enumerate(row['blocks']):
            legacy = matrix[(row['cyclic_rotation']+index)%8]
            need(block['historical_pattern_id'] == legacy['id'] and block['role'] == legacy['role'], 'P7_stream_order_or_label')
            need(actual[4*index:4*index+4] == block['expected_absolute_source_ticks'], 'P7_block_absolute_events')
            need(bits(row['source_isi_s'][4*index+1:4*index+4]) == bits(legacy['isi_s'][1:]),
                'P7_stream_changed_historical_intervals')
            if index:
                need(actual[4*index]-actual[4*index-1] == row['last_to_first_gap_ticks'], 'P7_gap_is_onset_to_onset')
            reset = block['reset_before_block_at_tick']
            need(block['frozen_P6_response_begin_tick'] == actual[4*index+3]
                and block['frozen_P6_response_end_tick'] == reset+30000
                and block['early_source_interval_begin_tick'] == actual[4*index], 'P7_changed_frozen_response_window')
            local = ticks(block['source_isi_decimal_s_after_reset'])
            need(local == block['expected_source_ticks_after_reset'] and [reset+x for x in local] == actual[4*index:4*index+4],
                'P7_reset_changed_actual_input')
            end = row['blocks'][index+1]['reset_before_block_at_tick']-1 if index < 7 else row['end_tick']
            need(block['reset_capture_end_tick'] == end and end > actual[4*index+3]+20, 'P7_reset_clipped_block')
        mate = next(x for x in streams if x['cyclic_rotation'] == row['cyclic_rotation']
            and x['last_to_first_gap_ticks'] == row['last_to_first_gap_ticks']
            and x['reset_before_each_pattern'] != row['reset_before_each_pattern'])
        need(mate['expected_source_ticks'] == actual and bits(mate['source_isi_s']) == bits(row['source_isi_s']),
            'P7_reset_confound_changed_stimulus')
    need(corpus['single_pattern_presentations_per_frozen_model'] == 401+len(controls)
        and corpus['continuous_and_reset_root_windows_per_frozen_model'] == 216, 'P7_condition_accounting')


def mutation_checks(corpus, original):
    mutations = [
        ('source_cannot_be_promoted_to_runtime', lambda c: c.update(runtime_execution_allowed=True)),
        ('changed_historical_ulp_rejected', lambda c: c['nominal_target_exact']['isi_s'].__setitem__(1,
            math.nextafter(c['nominal_target_exact']['isi_s'][1], math.inf))),
        ('moved_jitter_endpoint_rejected', lambda c: c['jitter'][0]['variants'][0]['expected_source_ticks'].__setitem__(-1, 99999)),
        ('missing_finite_support_rejected', lambda c: c['jitter'][0]['variants'].pop()),
        ('inflated_unique_count_rejected', lambda c: c['jitter'][0].update(unique_pattern_count=100)),
        ('unbalanced_presentations_rejected', lambda c: c['jitter'][0]['presentation_variant_indices'].__setitem__(slice(None), [0]*100)),
        ('independence_claim_rejected', lambda c: c['jitter'][0]['sampling'].update(repeated_presentations_are_independent_samples=True)),
        ('wrong_gap_definition_rejected', lambda c: c['continuous_streams'][0].update(last_to_first_gap_ticks=1001)),
        ('clipped_tail_rejected', lambda c: c['continuous_streams'][0].update(end_tick=c['continuous_streams'][0]['end_tick']-1)),
        ('insufficient_budget_rejected', lambda c: c['continuous_streams'][0].update(maximum_samples=200001)),
        ('reset_changed_input_rejected', lambda c: c['continuous_streams'][1]['blocks'][1].update(reset_before_block_at_tick=0)),
        ('unreported_extra_reset_rejected', lambda c: c['continuous_streams'][0].update(root_reset_count=8)),
    ]
    results = []
    for name, change in mutations:
        candidate = deepcopy(corpus)
        change(candidate)
        try:
            audit(candidate, original)
        except ValueError:
            results.append({'id': name, 'passed': True})
        else:
            raise ValueError('P7_mutation_escaped:'+name)
    return results
