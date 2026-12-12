"""Raw content/schema1 identity shared with the native recognition codec.

This attests bytes, not scientific validity. Supply the independently decoded
request duration and restore raw metadata before hashing a JSON projection.
"""
import hashlib
import struct
from .trace_io import TraceError


def _require(value, reason):
    if not value:
        raise TraceError(reason)


class _Hash:
    def __init__(self):
        self.hash = hashlib.sha256()
        self.buffer = bytearray()

    def put(self, raw):
        raw = memoryview(raw)
        while raw:
            size = min(len(raw), 65536-len(self.buffer))
            self.buffer.extend(raw[:size])
            raw = raw[size:]
            if len(self.buffer) == 65536:
                self.hash.update(self.buffer)
                self.buffer.clear()

    def count(self, value):
        _require(type(value) is int and 0 <= value < 2**64, 'recognition_content_count')
        self.put(struct.pack('<Q', value))

    def number(self, value):
        _require(type(value) in (int, float), 'recognition_content_number')
        self.put(struct.pack('<d', value))

    def flag(self, value):
        _require(type(value) is bool, 'recognition_content_flag')
        self.put(bytes([int(value)]))

    def text(self, value):
        _require(type(value) is str, 'recognition_content_text')
        raw = value.encode('utf-8')
        self.count(len(raw))
        self.put(raw)

    def numbers(self, values):
        _require(type(values) is list, 'recognition_content_array')
        self.count(len(values))
        for value in values:
            self.number(value)

    def finish(self):
        self.hash.update(self.buffer)
        return self.hash.hexdigest()


def recognition_content_id(observation, duration, *, samples=None):
    """Hash inline or streamed rows; reject short and surplus sample sources."""
    schema = observation.get('schema_version')
    if schema == 3:
        schema = observation.get('source_observation_schema')
        count = observation.get('sample_count')
    else:
        count = len(observation['samples'])
    _require(type(schema) is int and schema in (1, 2), 'recognition_content_schema')
    _require(type(count) is int and count >= 0, 'recognition_content_sample_count')
    reset = observation.get('reset_policy')
    _require(reset in ('reset_per_trial', 'preserve_neuron_dynamics'), 'recognition_content_reset_policy')
    h = _Hash()
    h.text('nmrec-recognition-content/schema1')
    for key in ('run_id', 'trial_id', 'sample_id', 'label', 'pattern_hash'):
        h.text(observation[key])
    pattern = observation['pattern_isi']
    _require(type(pattern) is list, 'recognition_content_pattern')
    h.count(len(pattern))
    h.count(1)
    for value in pattern:
        h.number(value)
    h.number(duration)
    h.count(observation['maximum_samples'])
    h.put(bytes([0 if reset == 'reset_per_trial' else 1]))
    h.flag(schema == 2)
    for key in ('model_before', 'model_after', 'reason'):
        h.text(observation[key])
    source = observation.get('threshold_potential_source') if schema == 2 else None
    _require(source is None or type(source) is dict, 'recognition_content_threshold_source')
    h.text(source['path'] if source is not None else '')
    h.text(source['class'] if source is not None else '')
    for key in ('begin', 'end', 'closed_at', 'frequency_hz'):
        h.number(observation[key])
    for key in ('armed', 'complete', 'valid'):
        h.flag(observation[key])
    h.numbers(observation['stimulus_times'])
    h.numbers(observation['spike_times'])
    h.count(count)
    seen = 0
    for sample in observation['samples'] if samples is None else samples:
        _require(seen < count, 'recognition_content_extra_sample')
        for key in ('time', 'stimulus', 'lt_output'):
            h.number(sample[key])
        if schema == 2:
            h.number(sample['lt_potential'])
        for key in ('soma', 'stimulus_history', 'spike_history'):
            h.numbers(sample[key])
        seen += 1
    _require(seen == count, 'recognition_content_truncated_samples')
    return h.finish()
