"""Audit every P7 CSV sample and frozen snapshot; never execute a model.

This component does not admit a Native process or a P6 parent. Its caller
must separately verify the closed process, source closure and sealed lineage.
LT output is the decision signal used by P6; neuron output stays separate.
"""
import copy
import math
import struct

from framed_artifacts import FramedArtifactReader
from robustness_execution_plan import attribute_events

FIELDS = ['tick', 'time', 'source', *[f'path{i}' for i in range(1, 5)],
          *[f'soma{i}' for i in range(1, 5)], 'lt_input', 'lt_decision',
          'lt_output', 'neuron_output']
DIGITAL = ['source', *[f'path{i}' for i in range(1, 5)], 'lt_output', 'neuron_output']


def need(value, reason):
    if not value:
        raise ValueError(reason)


def integer(value, maximum=1000001):
    need(type(value) is int and 0 <= value <= maximum, 'P7_reader_integer')
    return value


def binary64(parameter):
    data = parameter['data']
    need(parameter['binding'] is False and data['type'] == 'binary64' and
         type(data['value']) is str and len(data['value']) == 16, 'P7_reader_scalar_binding')
    value = struct.unpack('>d', bytes.fromhex(data['value']))[0]
    need(math.isfinite(value), 'P7_reader_scalar_nonfinite')
    return value


def audit_physical(physical, locked, codec, canonical):
    identity = physical['identity']
    need(identity == locked['identity'] and identity['kind'] == 'axone_external_probe_model' and
         identity['schema_version'] == 1 and identity['frequency_hz'] == 20000 and
         identity['root_order'] == ['DatasetMatrix', 'Axon', 'Neuron'] and
         len(identity['paths']) == 4, 'P7_reader_frozen_identity')
    need(len({p['id'] for p in identity['paths']}) == len({p['port'] for p in identity['paths']}) ==
         len({p['bank'] for p in identity['paths']}) == len({p['soma'] for p in identity['paths']}) == 4,
         'P7_reader_duplicate_physical_path')
    for label in ('tree', 'receiver'):
        before = physical[label+'_model_identity']
        need(before == physical[label+'_model_identity_after'] and before['valid'] is True and
             before['diagnostics'] == [] and canonical(before['model']) == before['sha256'] ==
             identity[label+'_sha256'], 'P7_reader_typed_snapshot')
        paths = [n['path'] for n in before['model']['nodes']]
        need(len(paths) == len(set(paths)), 'P7_reader_duplicate_snapshot_node')
    threshold = codec.snapshot_threshold(physical['receiver_model_identity'])
    need(type(locked['threshold']) in (int, float) and not isinstance(locked['threshold'], bool) and
         math.isfinite(locked['threshold']) and 0 < threshold == locked['threshold'],
         'P7_reader_frozen_threshold')
    nodes = identity['source']['nodes']
    need(len(nodes) == 1 and nodes[0]['path'] == '$' and nodes[0]['frequency_hz'] == '20000' and
         nodes[0]['class'] == 'NPulseGeneratorTransit', 'P7_reader_ordinary_single_source')
    parameters = nodes[0]['parameters']
    need(binary64(parameters['Amplitude']) == 1. and binary64(parameters['PulseLength']) == .001 and
         binary64(parameters['FrequencyDeviation']) == 0., 'P7_reader_source_profile')
    for key in ('UseTransitSignal', 'UsePatternOutput'):
        need(parameters[key]['binding'] is False and parameters[key]['data'] ==
             {'type': 'boolean', 'value': False}, 'P7_reader_source_mode')
    return threshold


def audit_lines(lines, window, physical, locked, codec, canonical, event_class):
    """Consume bounded lines once; retain events/statistics, never all rows."""
    threshold = audit_physical(physical, locked, codec, canonical)
    origin = integer(window['clock_origin_tick']); end = integer(window['local_end_tick'])
    samples = integer(window['maximum_samples'])
    need(samples == end+1 and integer(window['end_tick']) == origin+end and
         window['reset_before_window'] is True, 'P7_reader_window_clock')
    expected = window['expected_local_source_ticks']
    need(1 <= len(expected) <= 32 and all(integer(t) > 0 for t in expected) and
         expected == sorted(set(expected)) and expected[-1] < end and
         window['expected_absolute_source_ticks'] == [origin+t for t in expected], 'P7_reader_source_ticks')
    lines = iter(lines)
    need(next(lines, None) == ','.join(FIELDS)+'\n', 'P7_reader_columns')
    events = {name: event_class() for name in DIGITAL}
    maxima = {name: -math.inf for name in ('lt_input', 'lt_decision')}
    minima = {name: math.inf for name in maxima}
    count = 0; outputs_equal = True
    for tick, line in enumerate(lines):
        need(tick <= end and line.endswith('\n') and len(line.encode('utf-8')) <= 512,
             'P7_reader_row_budget')
        fields = line[:-1].split(',')
        need(len(fields) == len(FIELDS) and fields[0] == str(tick), 'P7_reader_row_shape_or_tick')
        values = {name: float(value) for name, value in zip(FIELDS, fields)}
        need(all(math.isfinite(v) for v in values.values()) and
             abs(values['time']-(origin+tick)/20000) <= 1e-10, 'P7_reader_nonfinite_or_absolute_clock')
        need(all(values[name] in (0., 1.) for name in DIGITAL), 'P7_reader_nonbinary_event_signal')
        for name, accumulator in events.items():
            accumulator.sample(tick, values[name])
        for name in maxima:
            maxima[name] = max(maxima[name], values[name]); minima[name] = min(minima[name], values[name])
        outputs_equal = outputs_equal and values['lt_output'] == values['neuron_output']
        count += 1
    need(count == samples, 'P7_reader_incomplete_samples')
    observed = {name: accumulator.finish(count) for name, accumulator in events.items()}
    source = observed['source']
    need(source == physical['source_events'] and [e['onset_tick'] for e in source] == expected and
         all(e['peak'] == 1. and not e['right_censored'] and
             abs(e['end_tick']-e['onset_tick']-20) <= 2 for e in source), 'P7_reader_actual_source_coverage')
    need([observed[f'path{i}'] for i in range(1, 5)] == physical['terminal_events'] and
         observed['neuron_output'] == physical['neuron_events'], 'P7_reader_reported_events')
    return {'window_id': window['id'], 'window_declaration': copy.deepcopy(window), 'samples': count, 'threshold': threshold,
            'events': observed, 'minimum': minima, 'maximum': maxima,
            'lt_and_neuron_output_waveforms_equal': outputs_equal,
            'terminal_right_censored': [bool(observed[f'path{i}'] and observed[f'path{i}'][-1]['right_censored'])
                                        for i in range(1, 5)],
            'every_sample_and_reported_event_checked': True,
            'native_execution_admitted_by_this_component': False}


def audit_framed(folder, trace_record, window, physical, locked, codec, canonical, event_class):
    reader = FramedArtifactReader(folder/trace_record['path'], trace_record)
    result = audit_lines(reader.lines(512), window, physical, locked, codec, canonical, event_class)
    result['artifact_verification'] = reader.verification()
    return result


def audit_window(folder, row, physical, locked, corpus_isi, codec, canonical, event_class, run_id):
    window = row['window']; stimulus = physical['stimulus']
    need(row['id'] == window['id'] and row['samples'] == window['maximum_samples'] and
         row['threshold'] == physical['threshold'] == locked['threshold'] and
         physical['capture_complete'] is True and physical['samples'] == row['samples'] and
         physical['reasons'] == [], 'P7_reader_complete_window_claim')
    need(stimulus['source_isi_s'] == corpus_isi and stimulus['source_event_count'] == len(corpus_isi) and
         stimulus['path_count'] == 4 and stimulus['frequency_hz'] == 20000 and
         stimulus['end_tick'] == window['local_end_tick'] and
         stimulus['maximum_samples'] == window['maximum_samples'] and
         stimulus['pulse_width_s'] == .001 and stimulus['amplitude'] == 1. and
         stimulus['output_event_threshold'] == .5 and stimulus['run_id'] == run_id and
         stimulus['trial_id'] == window['id'] and
         abs(stimulus['begin_s']-window['clock_origin_tick']/20000) <= 1e-12 and
         abs(stimulus['end_s']-window['end_tick']/20000) <= 1e-12,
         'P7_reader_effective_source_request')
    return audit_framed(folder, row['trace'], window, physical, locked, codec, canonical, event_class)


def audit_group(group, checked):
    need([r['window_id'] for r in checked] == [w['id'] for w in group['windows']] and
         all(r['every_sample_and_reported_event_checked'] is True and r['window_declaration'] == w
             for r,w in zip(checked,group['windows'])),
         'P7_reader_group_window_order_or_coverage')
    events = [{'window_id': r['window_id'], 'local_onset_tick': event['onset_tick']}
              for r in checked for event in r['events']['lt_output']]
    result = attribute_events(group, events, {r['window_id']: r['samples'] for r in checked})
    result['decision_signal'] = 'lt_output_same_as_P6'
    result['samples'] = sum(r['samples'] for r in checked)
    duration = (group['windows'][-1]['end_tick']-group['windows'][0]['clock_origin_tick'])/20000
    need(duration > 0, 'P7_reader_group_duration')
    result['clock_duration_seconds'] = duration
    result['extra_outputs_per_second'] = result['outside_events']/duration
    result['lt_and_neuron_output_waveforms_equal'] = all(r['lt_and_neuron_output_waveforms_equal'] for r in checked)
    result['original_target_anchor_counts'] = [
        {'block_id': b['id'], 'original_target_end_tick': b['original_target_end_tick'],
         'observed_event_count_after_original_end': sum(
             b['original_target_end_tick'] <= e['absolute_onset_tick'] <= b['observed_response_end_tick']
             for e in result['events'] if e['window_id'] == b['window_id']),
         'descriptive_alternative_anchor_not_a_second_classification': True}
        for b in group['blocks'] if 'original_target_end_tick' in b]
    return result
