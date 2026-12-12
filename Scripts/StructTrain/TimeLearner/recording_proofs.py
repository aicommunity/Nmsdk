"""Explicit read-only recognition proof sources; no filesystem discovery.

The caller binds a container record from its checked job/manifest and supplies
the independently declared request duration. Numeric metadata is restored from
the tiled raw context, then the native-compatible content ID is checked. These
checks do not replace the ordinary scientific validators.
"""
import copy
from contextlib import contextmanager
import io
import json
import re
import sqlite3
import struct
from pathlib import Path
from .artifact_ref import ArtifactResolver, _ArtifactStream, _identity
from .model_identity import canonical_model_sha256
from .recognition_content_identity import recognition_content_id
from .recording_members import MemberPaths
from .recording_observations import RecordedFrames
from .trace_io import FrameReader, MAX_CHUNK, TraceError


def _require(value, reason):
    if not value:
        raise TraceError(reason)


def _keys(value, names):
    _require(type(value) is dict and set(value) == set(names.split()), 'recorded_proof_fields')


def _count(value):
    _require(type(value) is int and 0 <= value <= 2**53-1, 'recorded_proof_count')
    return value


def _digest(value):
    _require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'recorded_proof_digest')
    return value


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, 'recorded_proof_duplicate_json_key')
            result[key] = value
        return result
    def constant(_):
        raise TraceError('recorded_proof_nonfinite_json')
    value = json.loads(raw, object_pairs_hook=unique, parse_constant=constant)
    _require(type(value) is dict, 'recorded_proof_object_required')
    return value


def _position(reference):
    return tuple(_count(reference[k]) for k in ('offset', 'sequence', 'preceding_raw_bytes'))


class _Schemas:
    def __init__(self, database):
        self.database = database

    def __contains__(self, stream):
        return self.database.execute('SELECT 1 FROM schemas WHERE stream=?', (stream,)).fetchone() is not None

    def __getitem__(self, stream):
        row = self.database.execute('SELECT definition FROM schemas WHERE stream=?', (stream,)).fetchone()
        _require(row is not None, 'recorded_proof_schema_missing')
        return json.loads(row[0])


class ProofSource:
    def __init__(self, root, container_record, index_reference, *, maximum_index_bytes, artifact_resolver=None):
        self.resolver = None
        self.index = None
        self._owns_resolver = artifact_resolver is None
        try:
            _keys(container_record, 'path bytes sha256')
            _count(container_record['bytes'])
            _digest(container_record['sha256'])
            _keys(index_reference, 'path bytes sha256')
            _require(index_reference['path'] == 'recording-objects/index.jsonl', 'recorded_proof_index_path')
            size = _count(index_reference['bytes'])
            _require(type(maximum_index_bytes) is int and 0 < size <= maximum_index_bytes, 'recorded_proof_index_budget')
            _digest(index_reference['sha256'])
            self.container = container_record['path']
            if artifact_resolver is None:
                self.resolver = ArtifactResolver(root, [container_record])
            else:
                _require(isinstance(artifact_resolver, ArtifactResolver) and
                         artifact_resolver.root == Path(root).resolve(strict=True) and
                         artifact_resolver.records.get(self.container) == container_record,
                         'recorded_proof_shared_resolver_binding_changed')
                self.resolver = artifact_resolver
            reference = self.resolver.reference_for(index_reference['path'], self.container)
            _require(reference['bytes'] == size and reference['sha256'] == index_reference['sha256'],
                     'recorded_proof_index_binding_changed')
            self.index = MemberPaths()
            self.index.database.execute('CREATE TABLE proofs(id TEXT PRIMARY KEY,body TEXT) WITHOUT ROWID')
            self.index.database.execute('CREATE TABLE segments(id TEXT PRIMARY KEY,body TEXT) WITHOUT ROWID')
            header = False
            with self.resolver.open(reference) as data:
                while True:
                    line = data.readline(MAX_CHUNK+2)
                    if not line:
                        break
                    _require(line.endswith(b'\n') and len(line) <= MAX_CHUNK+1, 'recorded_proof_index_line_budget_or_truncation')
                    value = _json(line)
                    if not header:
                        _keys(value, 'kind schema_version')
                        _require(value['kind'] == 'nmsdk_session_recognition_objects' and
                                 type(value['schema_version']) is int and value['schema_version'] == 1,
                                 'recorded_proof_index_header')
                        header = True
                    elif 'content_id' in value:
                        _keys(value, 'content_id samples raw_context lt_segments')
                        _digest(value['content_id'])
                        _count(value['lt_segments'])
                        self.index.database.execute('INSERT INTO proofs VALUES(?,?)',
                                                    (value['content_id'], json.dumps(value)))
                    else:
                        _keys(value, 'lt_segment_key segment')
                        _require(type(value['lt_segment_key']) is str and type(value['segment']) is dict,
                                 'recorded_proof_index_segment')
                        self.index.database.execute('INSERT INTO segments VALUES(?,?)',
                                                    (value['lt_segment_key'], json.dumps(value['segment'])))
            _require(header, 'recorded_proof_index_empty')
            self.index.database.commit()
        except sqlite3.IntegrityError as error:
            self.close()
            raise TraceError('recorded_proof_index_duplicate') from error
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.resolver is not None:
            if self._owns_resolver:
                self.resolver.close()
            self.resolver = None
        if self.index is not None:
            self.index.close()
            self.index = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _row(self, table, key):
        _require(self.index is not None, 'recorded_proof_source_closed')
        row = self.index.database.execute('SELECT body FROM '+table+' WHERE id=?', (key,)).fetchone()
        _require(row is not None, 'recorded_proof_object_missing')
        return _json(row[0])

    def _frames(self, path, table, reference, identity=None):
        _require(_identity(path) == table.identity, 'recorded_proof_source_changed')
        stream_id, trial = _count(reference['stream']), _count(reference['trial'])
        with path.open('rb') as data:
            first = True
            revision = None
            for frame in FrameReader(data, position=_position(reference)):
                _require(table.frames.get(frame.sequence) == frame.checksum, 'recorded_proof_source_frame_changed')
                if first:
                    first = False
                    _require(frame.kind == 3 and (frame.stream, frame.trial, frame.schema) == (stream_id, trial, stream_id) and
                             (identity is None or _json(frame.payload) == identity), 'recorded_proof_trial_identity_changed')
                    revision = frame.revision
                    continue
                if (frame.stream, frame.trial) != (stream_id, trial):
                    continue
                _require(frame.schema == stream_id and frame.revision == revision, 'recorded_proof_revision_changed')
                yield frame
                if frame.kind == 7:
                    _require(_identity(path) == table.identity, 'recorded_proof_source_changed')
                    return
        raise TraceError('recorded_proof_observation_not_closed')

    def _segments(self, entry, path, table):
        local = entry['samples']
        prefix = str(local['stream'])+'/'+str(local['trial'])+'/'
        for ordinal in range(_count(entry['lt_segments'])):
            segment = self._row('segments', prefix+str(ordinal))
            _keys(segment, 'kind schema_version identity values availability sample_count status')
            _require(segment['kind'] == 'nmsdk_recorded_lt_readout_segment' and
                     type(segment['schema_version']) is int and segment['schema_version'] == 1, 'recorded_proof_lt_schema')
            identity = segment['identity']
            _require(identity['physical_stream'] == local['stream'] and identity['physical_trial'] == local['trial'] and
                     identity['role'] == 'lt_readout' and identity['availability_stream'] == segment['availability']['stream'] and
                     segment['values']['stream'] != segment['availability']['stream'], 'recorded_proof_lt_physical_binding')
            for role in ('values', 'availability'):
                reference = segment[role]
                _keys(reference, 'stream trial offset sequence preceding_raw_bytes')
                metadata = dict(identity)
                if role == 'availability':
                    metadata.update(role='lt_readout_availability', values_stream=segment['values']['stream'])
                closed = False
                for frame in self._frames(path, table, reference, metadata):
                    if frame.kind == 4:
                        continue
                    _require(frame.kind == 7, 'recorded_proof_lt_record')
                    status = _json(frame.payload)
                    _require(status.pop('sample_count') == _count(segment['sample_count']) and status == segment['status'],
                             'recorded_proof_lt_status_or_count')
                    closed = True
                _require(closed, 'recorded_proof_lt_not_closed')

    def _raw_context(self, entry, packet, duration, path, table):
        reference = entry['raw_context']
        _keys(reference, 'kind schema_version stream trial offset sequence preceding_raw_bytes bytes identity')
        _require(reference['kind'] == 'nmsdk_recorded_raw_context' and type(reference['schema_version']) is int and
                 reference['schema_version'] == 1, 'recorded_proof_raw_context_schema')
        identity = dict(kind='recognition_raw_context', content_id=entry['content_id'])
        if packet['model_before']:
            identity['model_revision_sha256'] = packet['model_before']
        _require(reference['identity'] == identity, 'recorded_proof_raw_context_identity')
        arrays = [packet[k] for k in ('pattern_isi', 'stimulus_times', 'spike_times')]
        _require(all(type(a) is list for a in arrays), 'recorded_proof_raw_context_arrays')
        size = 80+8*sum(map(len, arrays))
        _require(_count(reference['bytes']) == size, 'recorded_proof_raw_context_size')

        def chunks():
            offset = 0
            seen = False
            for frame in self._frames(path, table, reference, identity):
                if frame.kind == 6:
                    _require(not seen and len(frame.payload) >= 16, 'recorded_proof_snapshot_part')
                    at, total = struct.unpack_from('<QQ', frame.payload)
                    block = frame.payload[16:]
                    _require(at == offset and total == size and 0 < len(block) <= size-offset,
                             'recorded_proof_snapshot_order_or_length')
                    offset += len(block)
                    seen = offset == size
                    yield block
                else:
                    _require(frame.kind == 7, 'recorded_proof_snapshot_record')
                    status = _json(frame.payload)
                    _require(seen and status.get('sample_count') == 0 and status.get('complete') is True and
                             status.get('valid') is True and type(status.get('reason')) is str,
                             'recorded_proof_snapshot_closure')
            _require(seen, 'recorded_proof_snapshot_missing')

        result = copy.deepcopy(packet)
        def same(value, original):
            _require(type(original) in (int, float) and value == original, 'recorded_proof_raw_context_semantics_changed')
            return value
        with io.BufferedReader(_ArtifactStream(chunks()), buffer_size=65536) as data:
            raw = data.read(80)
            _require(len(raw) == 80 and raw[:8] == b'NMRCTX01', 'recorded_proof_raw_context_header')
            rows, cols, inputs, spikes = struct.unpack_from('<QQQQ', raw, 8)
            _require((rows, cols, inputs, spikes) == (len(arrays[0]), 1, len(arrays[1]), len(arrays[2])),
                     'recorded_proof_raw_context_shape')
            values = struct.unpack_from('<5d', raw, 40)
            same(values[0], duration)
            for key, value in zip(('begin', 'end', 'closed_at', 'frequency_hz'), values[1:]):
                result[key] = same(value, packet[key])
            for key in ('pattern_isi', 'stimulus_times', 'spike_times'):
                for i, original in enumerate(packet[key]):
                    raw = data.read(8)
                    _require(len(raw) == 8, 'recorded_proof_raw_context_truncated')
                    result[key][i] = same(struct.unpack('<d', raw)[0], original)
            _require(data.read(1) == b'', 'recorded_proof_raw_context_trailing_bytes')
        return result

    def contains(self, content):
        _require(self.index is not None, 'recorded_proof_source_closed')
        _digest(content)
        return self.index.database.execute('SELECT 1 FROM proofs WHERE id=?', (content,)).fetchone() is not None

    def resolve(self, packet, duration):
        """Return the ordinary observation view, with a checked lazy row source."""
        _require(type(packet) is dict and packet.get('kind') == 'native_recognition_trial' and
                 type(packet.get('schema_version')) is int and packet['schema_version'] == 3 and
                 type(packet.get('source_observation_schema')) is int and packet['source_observation_schema'] in (1, 2),
                 'recorded_proof_observation_schema')
        _require(_count(packet['sample_count']) <= _count(packet['maximum_samples']), 'recorded_proof_sample_budget')
        reference = packet['samples_ref']
        _keys(reference, 'kind schema_version content_id')
        _require(reference['kind'] == 'nmsdk_recorded_recognition_samples' and type(reference['schema_version']) is int and
                 reference['schema_version'] == 2, 'recorded_proof_reference_schema')
        entry = self._row('proofs', _digest(reference['content_id']))
        local = entry['samples']
        _keys(local, 'kind schema_version container stream trial channels offset sequence preceding_raw_bytes')
        _require(local['kind'] == 'nmsdk_recorded_recognition_samples' and type(local['schema_version']) is int and
                 local['schema_version'] == 1 and local['container'] == 'recording.nmrec' and _count(local['channels']) > 0,
                 'recorded_proof_local_reference')
        _require(self.resolver is not None, 'recorded_proof_source_closed')
        path, table, _ = self.resolver.trace_source_at(self.container, local)
        self._segments(entry, path, table)
        local_packet = copy.deepcopy(packet)
        local_packet['samples_ref'] = local
        _require(table.frames.get_packet((local['stream'], local['trial'])) == canonical_model_sha256(local_packet),
                 'recorded_proof_observation_metadata_changed')
        restored = self._raw_context(entry, packet, duration, path, table)
        frames = RecordedFrames(path, local_packet, {path: (table.identity, _Schemas(table.paths.database), table.frames)})
        result = {k: v for k, v in restored.items() if k not in ('source_observation_schema', 'samples_ref', 'sample_count')}
        result.update(schema_version=packet['source_observation_schema'], samples=frames)
        _require(recognition_content_id(result, duration) == reference['content_id'], 'recorded_proof_content_identity_changed')
        frames.proof_source = self
        return result


class ProofContext:
    """Explicit declared-source routing on disk; never discover or choose aliases.

    Keep the context open while consuming its lazy observations. The signed job
    envelope is verified separately by unwrap_source_job before construction.
    """
    def __init__(self, root, declarations):
        self.routes = None
        self.sources = []
        try:
            from .recording_source_jobs import validate_sources
            declarations = validate_sources(declarations)
            self.routes = MemberPaths()
            self.routes.database.execute('CREATE TABLE routes(id TEXT PRIMARY KEY,source INTEGER) WITHOUT ROWID')
            for ordinal, declaration in enumerate(declarations):
                source = ProofSource(root, declaration['container'], declaration['index'],
                                     maximum_index_bytes=declaration['maximum_index_bytes'])
                self.sources.append(source)
                for content in declaration['content_ids']:
                    source._row('proofs', content)
                    self.routes.database.execute('INSERT INTO routes VALUES(?,?)', (content, ordinal))
            self.routes.database.commit()
        except BaseException:
            self.close()
            raise

    def close(self):
        for source in self.sources:
            source.close()
        self.sources.clear()
        if self.routes is not None:
            self.routes.close()
            self.routes = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def resolve(self, packet, duration):
        _require(self.routes is not None, 'recorded_proof_context_closed')
        reference = packet.get('samples_ref') if type(packet) is dict else None
        _keys(reference, 'kind schema_version content_id')
        _require(reference['kind'] == 'nmsdk_recorded_recognition_samples' and
                 type(reference['schema_version']) is int and reference['schema_version'] == 2,
                 'recorded_proof_reference_schema')
        content = _digest(reference['content_id'])
        row = self.routes.database.execute('SELECT source FROM routes WHERE id=?', (content,)).fetchone()
        _require(row is not None, 'recorded_proof_source_missing')
        return self.sources[row[0]].resolve(packet, duration)

    def contains(self, content):
        _require(self.routes is not None, 'recorded_proof_context_closed')
        _digest(content)
        return self.routes.database.execute('SELECT 1 FROM routes WHERE id=?', (content,)).fetchone() is not None


class _CombinedProofSource:
    """Explicit input/output routing, with the same ambiguity refusal as C++."""
    def __init__(self, output, input_source):
        self.output, self.input_source = output, input_source

    def contains(self, content):
        return self.output.contains(content) or self.input_source.contains(content)

    def resolve(self, packet, duration):
        reference = packet.get('samples_ref') if type(packet) is dict else None
        _keys(reference, 'kind schema_version content_id')
        _require(reference['kind'] == 'nmsdk_recorded_recognition_samples' and
                 type(reference['schema_version']) is int and reference['schema_version'] == 2,
                 'recorded_proof_reference_schema')
        content = _digest(reference['content_id'])
        own = self.output.contains(content)
        foreign = self.input_source.contains(content)
        _require(not (own and foreign), 'recorded_proof_source_ambiguous')
        _require(own or foreign, 'recorded_proof_source_missing')
        return (self.output if own else self.input_source).resolve(packet, duration)


def combine_sources(*sources):
    """Borrow explicit sources for one operation; their owners keep them open.

    Repeated references to the same checked physical carrier share its reader.
    Distinct carriers never acquire an implicit preference for overlapping IDs.
    """
    result, carriers = None, set()
    for source in sources:
        if source is None:
            continue
        if isinstance(source, ProofSource):
            _require(source.resolver is not None, 'recorded_proof_source_closed')
            key = (source.resolver.root, source.container,
                   source.resolver.records[source.container]['sha256'])
            if key in carriers:
                continue
            carriers.add(key)
        _require(callable(getattr(source, 'contains', None)) and callable(getattr(source, 'resolve', None)),
                 'recorded_proof_source_interface')
        result = source if result is None else _CombinedProofSource(result, source)
    return result


@contextmanager
def job_proof_source(directory, *, input_source=None):
    """Use only the index declared by an already signed job artifact inventory.

    This binds storage bytes; it does not attest execution or replace policy and
    scientific auditing. The returned source is valid within this scope only.
    """
    from .artifact_context import artifact_scope
    with artifact_scope(directory) as scope:
        name = 'recording-objects/index.jsonl'
        if scope is None or name not in scope.records:
            yield input_source
            return
        with ProofSource(scope.root, scope.records['recording.nmrec'], scope.records[name],
                         maximum_index_bytes=1024**3, artifact_resolver=scope.resolver) as source:
            yield source if input_source is None else _CombinedProofSource(source, input_source)
