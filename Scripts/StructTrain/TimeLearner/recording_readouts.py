"""Pinned LT readouts for reports; absence remains distinct from a measured zero.

The caller owns ArtifactResolver (usually through artifact_scope). A complete
container is verified once before seeking the paired typed streams. This is
telemetry access, without a new scientific verdict or a reconstructed clock.
"""
import itertools
import json
import math
import struct
from .artifact_ref import _identity
from .trace_io import FrameReader, PART, TraceError
from .native_evidence import parse_json_bytes


def _require(value, reason):
    if not value:
        raise TraceError(reason)


def _rows(path, table, row, scalar, columns):
    trial, stream, position, metadata = row
    position, metadata = json.loads(position), json.loads(metadata)
    count = 0
    pending = bytearray()
    width = struct.calcsize(scalar)
    with path.open('rb') as data:
        reader = FrameReader(data, position=tuple(position[k] for k in ('offset','sequence','preceding_raw_bytes')))
        first = True
        for frame in reader:
            _require(table.frames.get(frame.sequence) == frame.checksum, 'lt_recording_source_changed')
            if first:
                _require(frame.kind == 3 and (frame.trial, frame.stream) == (trial, stream) and
                         parse_json_bytes(frame.payload) == metadata, 'lt_trial_position_changed')
                revision, schema = frame.revision, frame.schema
                first = False
                continue
            if (frame.trial, frame.stream) != (trial, stream):
                continue
            _require((frame.revision, frame.schema) == (revision, schema), 'lt_trial_identity_changed')
            if frame.kind == 4:
                cursor = 0
                while cursor < len(frame.payload):
                    _require(cursor+4+PART.size <= len(frame.payload), 'lt_sample_length')
                    size, = struct.unpack_from('<I', frame.payload, cursor)
                    cursor += 4
                    ordinal, time, offset, total, elements = PART.unpack_from(frame.payload, cursor)
                    _require(size == PART.size+elements*width and elements > 0 and
                             cursor+size <= len(frame.payload) and ordinal == count and total == columns and
                             offset*width == len(pending) and offset+elements <= total, 'lt_sample_shape_or_order')
                    bits = frame.payload[cursor+8:cursor+16]
                    _require(not offset or bits == timestamp, 'lt_sample_timestamp_changed')
                    timestamp = bits
                    pending.extend(frame.payload[cursor+PART.size:cursor+size])
                    cursor += size
                    if offset+elements == total:
                        yield dict(kind='sample', time=time, time_bits=bits,
                                   values=struct.unpack('<'+scalar*columns, pending))
                        pending.clear()
                        count += 1
            elif frame.kind == 7:
                status = parse_json_bytes(frame.payload)
                _require(not pending and status.get('sample_count') == count, 'lt_observation_count')
                yield dict(kind='status', value=status)
                return
        raise TraceError('lt_observation_missing')


def iter_lt_readouts(resolver, container, physical_trial_id):
    """Yield samples and a closing status for each actual LT source segment.

    raw_values preserves binary64 NaN/signed-zero bits; values uses None only
    where the int32 availability mask says the native signal was unavailable.
    Always exhaust this iterator to compare both stream closures.
    """
    _require(type(physical_trial_id) is str and bool(physical_trial_id), 'lt_physical_trial_id')
    bound = resolver.records.get(container)
    _require(bound is not None, 'lt_container_binding_missing')
    path, table = resolver._container(container, bound['sha256'])
    _require(bound['bytes'] == table.identity[2], 'lt_container_size')
    query = 'SELECT trial,stream,position,metadata FROM trials WHERE physical_id=? AND role=? ORDER BY trial'
    values = table.paths.database.execute(query, (physical_trial_id, 'lt_readout'))
    masks = table.paths.database.execute(query, (physical_trial_id, 'lt_readout_availability'))
    found = False
    for pair in itertools.zip_longest(values, masks):
        _require(all(row is not None for row in pair), 'lt_paired_observation_missing')
        found = True
        value_row, mask_row = pair
        metadata, mask_metadata = (json.loads(row[3]) for row in pair)
        _require(metadata.get('availability_stream') == mask_row[1] and
                 mask_metadata.get('values_stream') == value_row[1], 'lt_stream_binding_changed')
        a = {k:v for k,v in metadata.items() if k != 'role'}
        b = {k:v for k,v in mask_metadata.items() if k not in ('role','values_stream')}
        _require(a == b, 'lt_paired_identity_changed')
        _require(type(metadata.get('source_available')) is bool and type(metadata.get('potential_external')) is bool and
                 metadata.get('source_scope') == 'relative_to_native_neuron' and
                 metadata.get('sample_phase') == 'native_after_children', 'lt_source_metadata')
        definitions = []
        for row in pair:
            schema = table.paths.database.execute('SELECT definition FROM schemas WHERE stream=?', (row[1],)).fetchone()
            _require(schema is not None, 'lt_schema_missing')
            definitions.append(json.loads(schema[0]))
        v, m = definitions
        _require(v['value_type'] == 'float64' and 'dimensions' not in v and
                 [c['name'] for c in v['channels']] == ['lt_potential','lt_output','lt_threshold'] and
                 m['value_type'] == 'int32' and 'dimensions' not in m and
                 [c['name'] for c in m['channels']] == ['lt_available'] and
                 m['channels'][0]['units'] == 'bitmask_potential1_output2_threshold4', 'lt_schema_changed')
        sources = tuple(c['source'] for c in v['channels'])
        closed = False
        for samples in itertools.zip_longest(_rows(path,table,value_row,'d',3), _rows(path,table,mask_row,'i',1)):
            _require(all(s is not None for s in samples), 'lt_paired_sample_count')
            sample, mask_sample = samples
            _require(sample['kind'] == mask_sample['kind'], 'lt_paired_sample_count')
            if sample['kind'] == 'status':
                _require(sample['value'] == mask_sample['value'], 'lt_paired_closure_changed')
                closed = True
                yield dict(kind='lt_readout_status', physical_trial_id=physical_trial_id,
                           metadata=metadata, status=sample['value'], scientific_verdict=None)
                continue
            _require(not closed and sample['time_bits'] == mask_sample['time_bits'], 'lt_paired_timestamp_changed')
            mask, = mask_sample['values']
            _require(0 <= mask <= 7, 'lt_availability_mask')
            _require(metadata['source_available'] or mask == 0, 'lt_unavailable_source')
            raw = sample['values']
            _require(all(mask & (1 << i) or math.isnan(raw[i]) for i in range(3)), 'lt_unavailable_ordinate')
            yield dict(kind='lt_readout_sample', time=sample['time'], availability=mask,
                       raw_values=raw, values=tuple(raw[i] if mask & (1 << i) else None for i in range(3)),
                       sources=sources, metadata=metadata)
        _require(closed, 'lt_observation_missing')
    _require(found, 'lt_readout_not_recorded')
    _require(_identity(path) == table.identity, 'lt_container_changed')
