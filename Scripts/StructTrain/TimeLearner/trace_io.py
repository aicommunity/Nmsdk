"""Bounded nmrec-v1 physical frames. Scientific validity belongs to adapters.

Header: 8-byte magic. Frame: <QHHQQQQII (52 bytes), SHA256 (32), payload.
Fields: seqno, type, codec, stream, trial, schema, revision, raw size, stored size.
SHA256 covers the packed header followed by the uncompressed payload.
Codec 0 is raw, 1 is an independent zlib stream. Type 65535 is terminal.
The terminal payload is <QQ: preceding frame count and preceding raw bytes.
"""
from dataclasses import dataclass
import hashlib
import struct
import zlib
import json
import math
from pathlib import Path, PurePosixPath

MAGIC = b'NMRREC01'
HEADER = struct.Struct('<QHHQQQQII')
TERMINAL = 65535
MAX_CHUNK = 1048576


class TraceError(ValueError):
    pass


@dataclass(frozen=True)
class Frame:
    sequence: int
    kind: int
    stream: int
    trial: int
    schema: int
    revision: int
    payload: bytes
    checksum: bytes = b''
    offset: int = 0
    preceding_raw_bytes: int = 0


class FrameWriter:
    """Physical writer; caller owns the stream and semantic lifecycle."""
    def __init__(self, stream, *, chunk_bytes=MAX_CHUNK, index=None):
        if type(chunk_bytes) is not int or not 4096 <= chunk_bytes <= MAX_CHUNK:
            raise TraceError('invalid_chunk_bound')
        self.stream, self.index, self.bound = stream, index, chunk_bytes
        self.sequence = self.raw_bytes = self.offset = 0
        self.closed = self.failed = False
        self._write(MAGIC)

    def _write(self, data):
        try:
            if self.stream.write(data) != len(data):
                raise OSError('short_recording_write')
            self.offset += len(data)
        except Exception:
            self.failed = True
            raise

    def append(self, kind, payload, *, stream=0, trial=0, schema=0, revision=0):
        if type(kind) is not int or not 1 <= kind <= 8:
            raise TraceError('recording_frame_type')
        return self._append(kind, payload, stream=stream, trial=trial, schema=schema, revision=revision)

    def _append(self, kind, payload, *, stream=0, trial=0, schema=0, revision=0):
        if self.closed or self.failed:
            raise TraceError('recording_not_writable')
        if type(payload) is not bytes or len(payload) > self.bound:
            raise TraceError('recording_payload_bound')
        if type(kind) is not int or not 1 <= kind <= TERMINAL:
            raise TraceError('recording_frame_type')
        if any(type(v) is not int or not 0 <= v < 2**64 for v in (stream, trial, schema, revision)):
            raise TraceError('recording_frame_identity')
        compressed = zlib.compress(payload, 1)
        codec, stored = (1, compressed) if len(compressed) < len(payload) else (0, payload)
        header = HEADER.pack(self.sequence, kind, codec, stream, trial, schema, revision,
                             len(payload), len(stored))
        offset = self.offset
        self._write(header)
        self._write(hashlib.sha256(header + payload).digest())
        self._write(stored)
        try:
            if self.index is not None:
                entry = struct.pack('<QQ', self.sequence, offset)
                if self.index.write(entry) != len(entry):
                    raise OSError('short_recording_index_write')
        except Exception:
            self.failed = True
            raise
        self.sequence += 1
        self.raw_bytes += len(payload)

    def finish(self):
        if self.closed:
            raise TraceError('recording_already_closed')
        self._append(TERMINAL, struct.pack('<QQ', self.sequence, self.raw_bytes))
        try:
            self.stream.flush()
            if self.index is not None:
                self.index.flush()
        except Exception:
            self.failed = True
            raise
        self.closed = True


class FrameReader:
    """A checked terminal establishes physical closure; diagnostic errors do not."""
    def __init__(self, stream, *, diagnostic=False, position=None):
        self.stream, self.diagnostic = stream, diagnostic
        self.complete = False
        self.error = None
        self.started = False
        self.position = position

    def __iter__(self):
        if self.started:
            raise TraceError('recording_reader_already_consumed')
        self.started = True
        try:
            yield from self._frames()
        except (TraceError, zlib.error, struct.error, OSError) as error:
            self.error = str(error)
            if not self.diagnostic:
                raise TraceError(self.error) from error

    def _exact(self, size):
        data = self.stream.read(size)
        if len(data) != size:
            raise TraceError('truncated_recording')
        return data

    def _frames(self):
        if self._exact(len(MAGIC)) != MAGIC:
            raise TraceError('unknown_recording_magic')
        sequence = total = 0
        offset=len(MAGIC)
        if self.position is not None:
            offset, sequence, total = self.position
            if any(type(n) is not int or not 0 <= n < 2**64 for n in self.position) or offset < len(MAGIC):
                raise TraceError('invalid_recording_position')
            self.stream.seek(offset)
        while True:
            header = self._exact(HEADER.size)
            seq, kind, codec, stream, trial, schema, revision, raw, stored = HEADER.unpack(header)
            if seq != sequence or kind not in (*range(1, 9), TERMINAL) or codec not in (0, 1):
                raise TraceError('recording_sequence_type_or_codec')
            if raw > MAX_CHUNK or stored > MAX_CHUNK or (codec == 0 and raw != stored):
                raise TraceError('recording_frame_length')
            digest = self._exact(32)
            payload = self._exact(stored)
            if codec:
                decoder = zlib.decompressobj()
                payload = decoder.decompress(payload, raw + 1)
                if (len(payload) != raw or not decoder.eof or decoder.unused_data or
                        decoder.unconsumed_tail):
                    raise TraceError('recording_compressed_length')
            if hashlib.sha256(header + payload).digest() != digest:
                raise TraceError('recording_checksum')
            if kind == TERMINAL:
                if (stream or trial or schema or revision or len(payload) != 16 or
                        struct.unpack('<QQ', payload) != (sequence, total)):
                    raise TraceError('recording_terminal_counts')
                if self.stream.read(1):
                    raise TraceError('recording_trailing_bytes')
                self.complete = True
                return
            yield Frame(seq, kind, stream, trial, schema, revision, payload, digest,offset,total)
            sequence += 1
            total += raw
            offset += HEADER.size+32+stored


PART = struct.Struct('<QdQQI')


def schema_elements(schema):
    base = {'channels','value_type','rest_convention'}
    if set(schema) == base:
        return len(schema['channels'])
    if (set(schema) != base | {'dimensions','layout'} or schema['layout'] != 'row-major' or
            len(schema['channels']) != 1 or type(schema['dimensions']) is not list or
            not 1 <= len(schema['dimensions']) <= 8):
        raise TraceError('recording_matrix_schema')
    total = 1
    for size in schema['dimensions']:
        if type(size) is not int or size <= 0 or size > (2**53-1)//total:
            raise TraceError('recording_matrix_dimension_bound')
        total *= size
    return total


class TraceSessionWriter:
    """Python conversion counterpart of the native RecordingSession."""
    def __init__(self, stream, identity, *, policy=None, index=None):
        from .recording_policy import default_policy, validate_policy
        self.policy = validate_policy(default_policy() if policy is None else policy)
        self.writer = FrameWriter(stream, chunk_bytes=self.policy['chunk_bytes'], index=index)
        self.streams, self.active = {}, {}
        self.trials = self.samples = self.observations = 0
        self.batch, self.batch_ids = bytearray(), None
        self.closed = False
        self._json(1, dict(identity=identity, recording=self.policy))

    def _flush(self):
        if self.batch:
            stream, trial, revision = self.batch_ids
            self.writer.append(4, bytes(self.batch), stream=stream, trial=trial,
                               schema=stream, revision=revision)
            self.batch.clear()

    def _json(self, kind, value, stream=0):
        if self.closed:
            raise TraceError('recording_session_closed')
        self._flush()
        state = self.active.get(stream, {})
        self.writer.append(kind, json.dumps(value, ensure_ascii=False, allow_nan=False,
                                           separators=(',', ':')).encode(), stream=stream,
                           schema=stream, trial=state.get('trial', 0), revision=state.get('revision', 0))

    def register_stream(self, channels, *, value_type='float64', rest_convention='raw_native', dimensions=None):
        if not channels or value_type not in ('float64', 'int32'):
            raise TraceError('invalid_recording_schema')
        names = set()
        for channel in channels:
            if (type(channel) is not dict or set(channel) != {'name', 'units', 'source'} or
                    not all(type(v) is str and v for v in channel.values()) or channel['name'] in names):
                raise TraceError('invalid_recording_channel')
            names.add(channel['name'])
        identity = len(self.streams)+1
        schema = dict(channels=channels, value_type=value_type, rest_convention=rest_convention)
        if dimensions is not None:
            schema.update(dimensions=dimensions,layout='row-major')
        schema_elements(schema)
        charge = len(json.dumps(schema,ensure_ascii=False,separators=(',',':')).encode())+128
        used = getattr(self,'schema_bytes',0)
        if len(self.streams)>=256 or used+charge>min(128*1024,self.policy['buffer_bytes']//8):
            raise TraceError('recording_schema_memory_budget')
        self.schema_bytes = used+charge
        self._json(2, schema, identity)
        self.streams[identity] = schema
        return identity

    def begin_trial(self, stream, identity, *, revision=0):
        if stream not in self.streams or stream in self.active:
            raise TraceError('recording_trial_sequence')
        self.trials += 1
        self.active[stream] = dict(trial=self.trials, revision=revision, rows=0)
        self._json(3, identity, stream)

    def append_sample(self, stream, timestamp, values):
        state, schema = self.active[stream], self.streams[stream]
        if len(values) != schema_elements(schema):
            raise TraceError('recording_sample_shape')
        width, code = (8, 'd') if schema['value_type'] == 'float64' else (4, 'i')
        tile = (self.policy['chunk_bytes']-40)//width
        ids = stream, state['trial'], state['revision']
        for offset in range(0, len(values), tile):
            count = min(tile, len(values)-offset)
            part = PART.pack(state['rows'], timestamp, offset, len(values), count)
            part += struct.pack('<'+code*count, *values[offset:offset+count])
            if ids != self.batch_ids or len(self.batch)+4+len(part) > self.policy['chunk_bytes']:
                self._flush()
            self.batch_ids = ids
            self.batch += struct.pack('<I', len(part)) + part
        state['rows'] += 1
        self.samples += 1

    def append_member(self,path,source,size,sha256,source_status='stored'):
        from .recording_members import append_member
        return append_member(self,path,source,size,sha256,source_status)

    def append_event(self, stream, event):
        if stream not in self.active:
            raise TraceError('recording_trial_not_active')
        event = dict(event)
        if type(event.get('time')) in (int, float):
            event['time_binary64_le'] = struct.pack('<d', event['time']).hex()
            if not math.isfinite(event['time']):
                event['time'] = None
        self._json(5, event, stream)

    def end_observation(self, stream, *, complete, valid, reason, **metadata):
        if type(complete) is not bool or type(valid) is not bool or type(reason) is not str:
            raise TraceError('recording_observation_status_required')
        state = self.active[stream]
        self._json(7, dict(metadata, complete=complete, valid=valid, reason=reason,
                           sample_count=state['rows']), stream)
        del self.active[stream]
        self.observations += 1

    def end_run(self, status):
        if self.active:
            raise TraceError('recording_observation_not_closed')
        terminal=dict(terminal=status,samples=self.samples,observations=self.observations)
        if getattr(self,'members',0):terminal['artifacts']=self.members
        self._json(1,terminal)
        self.writer.finish()
        self.closed = True
        if hasattr(self,'member_paths'):self.member_paths.close()


def iter_trace_records(stream, *, diagnostic=False):
    samples=observations=0
    try:
        for record in _iter_trace_records(stream,diagnostic=diagnostic):
            if record['kind']=='sample_tile':
                width=8 if record['value_type']=='float64' else 4
                if record['offset']+len(record['values'])//width==record['total']:
                    samples+=1
            elif record['kind']=='record' and record['type']==7:
                observations+=1
            yield record
    except TraceError as error:
        if not diagnostic:
            raise
        yield dict(kind='recording_status',physical_complete=False,lifecycle_closed=False,
                   error=str(error),samples=samples,observations=observations,scientific_verdict=None)


def _iter_trace_records(stream, *, diagnostic=False):
    """Validate semantic lifecycle and yield bounded sample tiles, never a verdict.

    Sample chunks contain repeated uint32 length + <QdQQI + typed values:
    row ordinal, actual time, channel offset, total channels, tile channels.
    Callers must consume the iterator to establish physical closure.
    """
    reader = FrameReader(stream, diagnostic=diagnostic)
    schemas, active = {}, {}
    run = ended = False
    last_trial = 0
    observations = samples = 0
    members = None

    def require(value, reason):
        if not value:
            raise TraceError(reason)

    def counter(value,expected):
        return type(value) in (int,float) and value==expected

    for frame in reader:
        yield dict(kind='frame_integrity', sequence=frame.sequence, checksum=frame.checksum,
                   offset=frame.offset,preceding_raw_bytes=frame.preceding_raw_bytes)
        if frame.kind==8:
            require(run and not ended,'recording_outside_run')
            if members is None:
                from .recording_members import MemberValidator
                members=MemberValidator()
            yield members.feed(frame)
            continue
        if members is not None:members.check_closed()
        if frame.kind in (1, 2, 3, 5, 7):
            try:
                def unique(pairs):
                    result = {}
                    for key, value in pairs:
                        require(key not in result, 'duplicate_recording_json_key')
                        result[key] = value
                    return result
                def invalid_constant(value):
                    raise TraceError('nonfinite_recording_json')
                value = json.loads(frame.payload, object_pairs_hook=unique,
                                   parse_constant=invalid_constant)
            except (ValueError, UnicodeError) as error:
                raise TraceError('invalid_recording_json') from error
            require(type(value) is dict, 'recording_json_object_required')
            if frame.kind == 5 and 'time_binary64_le' in value:
                try:
                    bits = bytes.fromhex(value['time_binary64_le'])
                    require(len(bits) == 8, 'recording_event_time_bits')
                    actual, = struct.unpack('<d', bits)
                    require(value.get('time') == actual or value.get('time') is None and not math.isfinite(actual),
                            'recording_event_time_disagrees')
                    value['time'] = actual
                except (TypeError, ValueError) as error:
                    raise TraceError('recording_event_time_bits') from error
        if frame.kind == 1:
            require(frame.stream == frame.trial == frame.schema == frame.revision == 0,
                    'recording_run_identity')
            if not run:
                require(set(value) == {'identity', 'recording'}, 'recording_run_header')
                from .recording_policy import validate_policy
                validate_policy(value['recording'])
                schema_budget = min(128*1024,value['recording']['buffer_bytes']//8)
                schema_bytes = 0
                run = True
            else:
                count=members.count if members is not None else 0
                require(not active and not ended and set(value) == {'terminal', 'samples', 'observations'} | ({'artifacts'} if count else set())
                        and counter(value.get('artifacts',0),count) and counter(value['samples'],samples) and counter(value['observations'],observations),
                        'recording_run_terminal')
                ended = True
        else:
            require(run and not ended, 'recording_outside_run')
            require(frame.stream > 0 and frame.schema == frame.stream, 'recording_stream_identity')
        if frame.kind == 2:
            require(frame.stream == len(schemas)+1 and frame.trial == frame.revision == 0,
                    'recording_duplicate_schema')
            schema_bytes += len(frame.payload)+128
            require(len(schemas)<256 and schema_bytes<=schema_budget,'recording_schema_memory_budget')
            require(set(value) in ({'channels', 'value_type', 'rest_convention'},
                    {'channels', 'value_type', 'rest_convention','dimensions','layout'}) and
                    value['value_type'] in ('float64', 'int32') and
                    type(value['channels']) is list and value['channels'], 'recording_schema')
            names = set()
            for channel in value['channels']:
                require(type(channel) is dict and set(channel) == {'name', 'units', 'source'} and
                        all(type(v) is str and v for v in channel.values()) and
                        channel['name'] not in names, 'recording_channel')
                names.add(channel['name'])
            schemas[frame.stream] = value
            schema_elements(value)
        elif frame.kind == 3:
            require(frame.stream in schemas and frame.stream not in active and
                    frame.trial == last_trial+1, 'recording_trial_sequence')
            last_trial = frame.trial
            active[frame.stream] = dict(trial=frame.trial, revision=frame.revision,
                                       rows=0, offset=0, timestamp=None,
                                       snapshot_offset=0, snapshot_total=None)
        elif frame.kind in (4, 5, 6, 7):
            state = active.get(frame.stream)
            require(state is not None and (frame.trial, frame.revision) ==
                    (state['trial'], state['revision']), 'recording_inactive_trial')
            if frame.kind == 4:
                schema = schemas[frame.stream]
                width = 8 if schema['value_type'] == 'float64' else 4
                cursor = 0
                require(bool(frame.payload), 'empty_sample_chunk')
                while cursor < len(frame.payload):
                    require(cursor + 4 <= len(frame.payload), 'truncated_sample_length')
                    length, = struct.unpack_from('<I', frame.payload, cursor); cursor += 4
                    require(length >= PART.size and cursor + length <= len(frame.payload), 'sample_tile_length')
                    row, timestamp, offset, total, count = PART.unpack_from(frame.payload, cursor)
                    require(length == PART.size + count * width and count > 0 and
                            total == schema_elements(schema) and row == state['rows'] and
                            offset == state['offset'] and offset + count <= total, 'sample_tile_shape_or_order')
                    # Preserve timestamp bits, including signed zero and NaN payload.
                    bits = frame.payload[cursor+8:cursor+16]
                    require(offset == 0 or bits == state['timestamp'], 'sample_tile_timestamp')
                    state['timestamp'] = bits
                    yield dict(kind='sample_tile', stream=frame.stream, trial=frame.trial,
                               revision=frame.revision, row=row, time=timestamp, offset=offset,
                               total=total, value_type=schema['value_type'],
                               values=frame.payload[cursor+PART.size:cursor+length])
                    state['offset'] += count
                    if state['offset'] == total:
                        state['offset'] = 0; state['rows'] += 1; samples += 1
                    cursor += length
            elif frame.kind == 6:
                require(len(frame.payload) >= 16, 'truncated_snapshot_part')
                offset, total = struct.unpack_from('<QQ', frame.payload)
                size = len(frame.payload)-16
                require(offset == state['snapshot_offset'] and offset+size <= total and
                        (size > 0 or total == 0), 'snapshot_part_order_or_length')
                require(state['snapshot_total'] is None or total == state['snapshot_total'],
                        'snapshot_total_changed')
                state['snapshot_total'] = total
                state['snapshot_offset'] += size
                if state['snapshot_offset'] == total:
                    state['snapshot_total'] = None; state['snapshot_offset'] = 0
            elif frame.kind == 7:
                require(state['offset'] == 0 and state['snapshot_total'] is None and
                        counter(value.get('sample_count'),state['rows']) and
                        type(value.get('complete')) is bool and type(value.get('valid')) is bool and
                        type(value.get('reason')) is str, 'recording_observation_closure')
                del active[frame.stream]; observations += 1
        if frame.kind != 4:
            yield dict(kind='record', type=frame.kind, stream=frame.stream, trial=frame.trial,
                       revision=frame.revision, value=value if frame.kind in (1, 2, 3, 5, 7) else frame.payload)
    if members is not None:members.check_closed()
    if not diagnostic:
        require(reader.complete and run and ended and not active, 'recording_semantic_incomplete')
    yield dict(kind='recording_status', physical_complete=reader.complete,
               lifecycle_closed=run and ended and not active, error=reader.error,
               samples=samples, observations=observations, scientific_verdict=None,
               **({'artifacts':members.count} if members is not None else {}))


def probe_rows(path, packet):
    """Known probe columns for legacy CSV or an explicit binary trace reference.

    Callers retain the ordinary packet scientific validation. Binary sources bind
    the closing packet to the requested packet and require the complete container.
    """
    path = Path(path)
    reference = path.with_suffix('.nmtrace')
    if path.suffix not in ('.nmrec','.nmtrace') and path.exists():
        import csv
        with path.open(newline='', encoding='utf-8') as stream:
            yield from csv.reader(stream)
        return
    expected_stream = None
    observation = packet.get('observation')
    spec = observation['specification'] if observation else packet['requested_specification']
    trial_id = spec['trial_id']
    if path.suffix != '.nmrec':
        from .native_evidence import load
        value = load(reference)
        if (type(value) is not dict or set(value) !=
                {'kind', 'schema_version', 'container', 'stream', 'packet_trial_id'} or
                value['kind'] != 'nmsdk_trace_reference' or type(value['schema_version']) is not int or
                value['schema_version'] != 1 or value['packet_trial_id'] != trial_id or
                type(value['stream']) is not int or value['stream'] <= 0):
            raise TraceError('invalid_probe_trace_reference')
        name = value['container']
        if (type(name) is not str or '\\' in name or ':' in name or
                PurePosixPath(name).is_absolute() or any(p in ('', '.', '..') for p in name.split('/'))):
            raise TraceError('probe_container_escape')
        path = reference.parent/name
        if not path.resolve(strict=True).is_relative_to(reference.parent.resolve(strict=True)):
            raise TraceError('probe_container_escape')
        expected_stream = value['stream']
    selected = None
    schemas = {}
    matched = closed = 0
    row = bytearray()
    with path.open('rb') as stream:
        for record in iter_trace_records(stream):
            if record['kind'] == 'record' and record['type'] == 2:
                schemas[record['stream']] = record['value']
            elif record['kind'] == 'record' and record['type'] == 3:
                if record['value'].get('trial_id') == trial_id and (
                        expected_stream is None or expected_stream == record['stream']):
                    matched += 1
                    if matched != 1:
                        raise TraceError('ambiguous_probe_trace_trial')
                    selected = record['stream'], record['trial']
                    schema = schemas[record['stream']]
                    if schema['value_type'] != 'float64':
                        raise TraceError('probe_requires_binary64')
                    yield ['time'] + [c['name'] for c in schema['channels']]
            elif record['kind'] == 'sample_tile' and selected == (record['stream'], record['trial']):
                row.extend(record['values'])
                if record['offset'] + len(record['values'])//8 == record['total']:
                    yield [record['time'], *struct.unpack('<'+'d'*record['total'], row)]
                    row.clear()
            elif record['kind'] == 'record' and record['type'] == 7 and selected == (record['stream'], record['trial']):
                if record['value'].get('packet') != packet:
                    raise TraceError('probe_packet_disagrees_with_recording')
                closed += 1
    if matched != 1 or closed != 1 or row:
        raise TraceError('probe_trace_not_closed')


def probe_trace_path(packet_path):
    """Use a declared binary reference when present; retain legacy CSV layout."""
    from .artifact_context import artifact_exists
    reference=Path(packet_path).with_suffix('.nmtrace')
    return reference if artifact_exists(reference) else Path(packet_path).with_suffix('.csv')


def iter_recognition_samples(stream, reference, schema, packet, expected_checksums):
    """Seek a verified container's trial; validate every selected row and closure."""
    reader = FrameReader(stream, position=(reference['offset'], reference['sequence'], reference['preceding_raw_bytes']))
    first = True
    rows = 0
    pending = bytearray()
    timestamp_bits = None
    from .recording_histories import HistoryReader
    history_reader=HistoryReader()
    histories=history_reader.values
    expected_names = ['stimulus']+[f'soma{i}' for i in range(reference['channels'])]+['lt_output']
    threshold = packet['source_observation_schema'] == 2
    if threshold:
        expected_names.append('lt_potential')
    if schema['value_type'] != 'float64' or [c['name'] for c in schema['channels']] != expected_names:
        raise TraceError('recorded_recognition_schema')
    for frame in reader:
        if expected_checksums.get(frame.sequence) != frame.checksum:
            raise TraceError('recorded_recognition_source_changed')
        if first:
            first = False
            if (frame.kind != 3 or (frame.stream, frame.trial, frame.schema) !=
                    (reference['stream'], reference['trial'], reference['stream']) or
                    json.loads(frame.payload).get('trial_id') != packet['trial_id']):
                raise TraceError('recorded_recognition_trial_identity')
            continue
        if (frame.stream, frame.trial) != (reference['stream'], reference['trial']):
            continue
        if frame.schema != reference['stream']:
            raise TraceError('recorded_recognition_schema_changed')
        if frame.kind == 4:
            history_reader.check_closed()
            cursor = 0
            while cursor < len(frame.payload):
                if cursor+4 > len(frame.payload):
                    raise TraceError('recorded_recognition_part_length')
                length, = struct.unpack_from('<I', frame.payload, cursor); cursor += 4
                if length < PART.size or cursor+length > len(frame.payload):
                    raise TraceError('recorded_recognition_part_length')
                row, time, offset, total, count = PART.unpack_from(frame.payload, cursor)
                bits = frame.payload[cursor+8:cursor+16]
                if (row != rows or offset != len(pending)//8 or total != len(expected_names) or
                        count <= 0 or offset+count > total or length != PART.size+count*8 or
                        (offset and bits != timestamp_bits)):
                    raise TraceError('recorded_recognition_sample_order_or_shape')
                timestamp_bits = bits
                pending.extend(frame.payload[cursor+PART.size:cursor+length]); cursor += length
                if offset+count == total:
                    values = struct.unpack('<'+'d'*total, pending); pending.clear()
                    sample = dict(time=time, stimulus=values[0], soma=list(values[1:reference['channels']+1]),
                                  lt_output=values[reference['channels']+1],
                                  stimulus_history=list(histories['stimulus_history']), spike_history=list(histories['spike_history']))
                    if threshold:
                        sample['lt_potential'] = values[-1]
                    rows += 1
                    yield sample
        elif frame.kind == 5:
            event = json.loads(frame.payload)
            if history_reader.apply(event):
                continue
            history_reader.check_closed()
            if event.get('kind') != 'raw_event_histories':
                raise TraceError('unknown_recorded_recognition_event')
            for name in histories:
                if type(event.get(name)) is not list:
                    raise TraceError('recorded_recognition_history_required')
                histories[name] = event[name]
                if name+'_binary64_le' in event:
                    raw = bytes.fromhex(event[name+'_binary64_le'])
                    if len(raw)%8:
                        raise TraceError('recorded_recognition_history_bits')
                    exact = list(struct.unpack('<'+'d'*(len(raw)//8), raw))
                    if exact != histories[name]:
                        raise TraceError('recorded_recognition_history_bits_disagree')
                    histories[name] = exact
        elif frame.kind == 7:
            history_reader.check_closed()
            footer = json.loads(frame.payload)
            if (pending or footer.get('packet') != packet or footer.get('sample_count') != rows or
                    rows != packet['sample_count']):
                raise TraceError('recorded_recognition_closure_changed')
            return
        else:
            raise TraceError('unexpected_recorded_recognition_frame')
    raise TraceError('recorded_recognition_observation_not_closed')
