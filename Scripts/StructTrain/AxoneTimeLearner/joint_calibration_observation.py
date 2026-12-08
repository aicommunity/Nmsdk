"""Independent full-frame reader for shared native Cal observations.

Expected requests come from the declared input panel, never measured metadata.
This module does not run models, choose thresholds, or attest physical ownership.
It accepts schema3 full physical soma observations and returns compact evidence.
"""
import math
import re
import sys

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256


def need(condition, reason):
    if not condition:
        raise ValueError('joint_cal_observation_' + reason)


def number(value):
    need(type(value) in (int, float) and math.isfinite(value), 'finite_number')
    return float(value)


def close(a, b):
    return abs(a-b) <= 32*sys.float_info.epsilon*max(1., abs(a), abs(b))


def sequence(value):
    need(type(value) is list, 'numeric_array')
    return [number(v) for v in value]


class History:
    """Reconstruct new events from possibly truncated native history buffers."""
    def __init__(self, begin):
        self.begin = begin
        self.watermark = None
        self.events = []

    def consume(self, values, time):
        values = sequence(values)
        need(all((v <= time or close(v, time)) and (i == 0 or v > values[i-1])
                 for i, v in enumerate(values)), 'history_order_or_future')
        for value in values:
            if self.watermark is None or value > self.watermark:
                if value >= self.begin or close(value, self.begin):
                    self.events.append(value)
        if values and (self.watermark is None or values[-1] > self.watermark):
            self.watermark = values[-1]


FIELDS = frozenset('kind schema_version run_id trial_id sample_id label pattern_hash pattern_isi '
    'reset_policy frequency_hz begin end closed_at maximum_samples model_before model_after '
    'armed complete censored valid reason stimulus_onset stimulus_times spike_times '
    'relative_stimulus_times relative_spike_times spike_count samples evaluation_verdict '
    'soma_layout threshold_potential_source'.split())
FRAME = frozenset('time stimulus lt_output soma stimulus_history spike_history lt_potential'.split())


def audit_observation(value, request):
    """Read every frame against an independent request; do not infer a verdict."""
    need(type(request) is dict, 'request')
    frequency = number(request['frequency_hz'])
    end_tick, channels = request['end_tick'], request['soma_channels']
    need(frequency > 0 and type(end_tick) is int and 1 <= end_tick <= 1000000 and
         type(channels) is int and 1 <= channels <= 64, 'request_grid')
    isi = sequence(request['pattern_isi'])
    ticks = request['source_ticks']
    need(isi and all(v > 0 for v in isi) and type(ticks) is list and len(ticks) == len(isi) and
         all(type(t) is int and 0 < t <= end_tick and (i == 0 or t > ticks[i-1])
             for i, t in enumerate(ticks)), 'request_packet')
    need(request['label'] in ('target', 'foil'), 'request_label')
    need(type(value) is dict and set(value) == FIELDS, 'field_set')
    need(value['kind'] == 'native_recognition_trial' and type(value['schema_version']) is int and
         value['schema_version'] == 3 and value['soma_layout'] == 'full_physical_receiver', 'schema')
    for key in ('run_id', 'trial_id', 'sample_id', 'label'):
        need(type(request[key]) is str and request[key] and value[key] == request[key], 'request_' + key)
    need(sequence(value['pattern_isi']) == isi and
         value['pattern_hash'] == canonical_model_sha256(isi), 'pattern_binding')
    need(value['reset_policy'] == 'reset_per_trial' and value['evaluation_verdict'] is None, 'reset_or_verdict')
    need(value['armed'] is True and value['complete'] is True and value['valid'] is True and
         value['censored'] is False and value['reason'] == 'window_closed', 'incomplete_capture')
    need(type(value['model_before']) is str and re.fullmatch('[0-9a-f]{64}', value['model_before']) and
         value['model_before'] == value['model_after'], 'model_changed')
    source = value['threshold_potential_source']
    need(type(source) is dict and set(source) == {'path', 'class', 'sample_phase', 'units'} and
         type(source['path']) is str and source['path'].startswith('$.') and source['path'].endswith('.Potential') and
         type(source['class']) is str and source['class'] and source['sample_phase'] == 'native_after_children' and
         source['units'] == 'model_units_SI_unverified', 'threshold_source')
    need(number(value['frequency_hz']) == frequency and number(value['maximum_samples']) == end_tick+1,
         'grid_metadata')
    begin, end, closed = (number(value[k]) for k in ('begin', 'end', 'closed_at'))
    need(begin >= 0 and end > begin and close(end, begin+end_tick/frequency) and close(end, closed), 'extent')
    frames = value['samples']
    need(type(frames) is list and len(frames) == end_tick+1, 'sample_count')
    stimuli, spikes = History(begin), History(begin)
    source_onsets, source_high = [], False
    output_onsets, output_high = [], False
    minimum, maximum = math.inf, -math.inf
    for tick, frame in enumerate(frames):
        need(type(frame) is dict and set(frame) == FRAME, 'frame_field_set')
        time = number(frame['time'])
        need(close(time, begin+tick/frequency) and
             (tick == 0 or time > number(frames[tick-1]['time'])), 'sample_clock')
        stimulus, output, potential = (number(frame[k]) for k in ('stimulus', 'lt_output', 'lt_potential'))
        need(stimulus in (0., 1.), 'ordinary_generator_amplitude')
        soma = sequence(frame['soma'])
        need(len(soma) == channels, 'full_soma_roster')
        high = stimulus > .5
        if high and not source_high:
            source_onsets.append(tick)
        source_high = high
        high = output > .5
        if high and not output_high:
            output_onsets.append(tick)
        output_high = high
        stimuli.consume(frame['stimulus_history'], time)
        spikes.consume(frame['spike_history'], time)
        minimum, maximum = min(minimum, potential), max(maximum, potential)
    need(source_onsets == ticks and not source_high, 'actual_source_packet')
    need(stimuli.events == sequence(value['stimulus_times']) and
         spikes.events == sequence(value['spike_times']), 'frame_event_disagreement')
    need(len(stimuli.events) == len(isi), 'native_stimulus_count')
    planned = begin
    for gap, actual in zip(isi, stimuli.events):
        planned += gap
        need((actual >= planned or close(actual, planned)) and
             (actual <= planned+1/frequency or close(actual, planned+1/frequency)), 'native_stimulus_timing')
    onset = stimuli.events[0]
    need(number(value['stimulus_onset']) == onset and
         number(value['spike_count']) == len(spikes.events), 'event_metadata')
    for key, events in (('relative_stimulus_times', stimuli.events), ('relative_spike_times', spikes.events)):
        declared = sequence(value[key])
        need(len(declared) == len(events) and all(close(a, b-onset) for a, b in zip(declared, events)), 'relative_events')
    return dict(complete=True, samples=len(frames), soma_channels=channels, frequency_hz=frequency,
                begin=begin, end=end, source_ticks=source_onsets, native_stimulus_times=stimuli.events,
                native_spike_times=spikes.events, output_onset_ticks=output_onsets,
                threshold_potential_min=minimum, threshold_potential_max=maximum,
                observation_sha256=canonical_model_sha256(value), model_sha256=value['model_before'],
                potential_units='arbitrary_model_units', classification_evaluated=False,
                threshold_selected=False, model_executed_by_reader=False)


def audit_shared_window(observations, requests):
    """Verify one common input clock/stream while keeping receiver states separate."""
    need(type(observations) is list and type(requests) is list and
         1 <= len(requests) <= 16 and len(observations) == len(requests), 'receiver_roster')
    ids = [row['receiver_id'] for row in requests]
    need(all(type(v) is str and v for v in ids) and len(ids) == len(set(ids)), 'receiver_ids')
    rows = [audit_observation(value, request) for value, request in zip(observations, requests)]
    first, first_request = observations[0], requests[0]
    for value, request in zip(observations[1:], requests[1:]):
        for key in ('sample_id', 'pattern_isi', 'source_ticks', 'frequency_hz', 'end_tick'):
            need(request[key] == first_request[key], 'different_declared_shared_input')
        for key in ('begin', 'end', 'stimulus_times'):
            need(value[key] == first[key], 'different_shared_clock_or_history')
        for a, b in zip(first['samples'], value['samples']):
            need(all(a[k] == b[k] for k in ('time', 'stimulus', 'stimulus_history')), 'different_shared_stream')
    return dict(complete=True, receivers=dict(zip(ids, rows)), shared_samples=len(first['samples']),
                all_frames_read=True, physical_ownership_attested=False, full_P8_accepted=False,
                models_executed=False)
