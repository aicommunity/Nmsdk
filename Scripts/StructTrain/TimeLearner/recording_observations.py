"""Bounded read-only recognition sample views over verified native containers."""
import copy
import hashlib
from pathlib import Path, PurePosixPath

from .native_evidence import load, require
from .model_identity import canonical_model_sha256
from .trace_io import iter_trace_records, iter_recognition_samples


def _identity(path):
    value = path.stat()
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns


class RecordedFrames(list):
    """List-compatible read-only sequence. Only two decoded rows are cached."""
    def __init__(self, path, packet, verified, *, maximum_index_entries=None):
        super().__init__()
        self.path = Path(path).resolve(strict=True)
        self.packet = copy.deepcopy(packet)
        self.reference = dict(packet['samples_ref'])
        self.count = packet['sample_count']
        self.cache = {}
        self.identity = _identity(self.path)
        entry = verified.get(self.path)
        if entry is None:
            execution = load(self.path.parent/'execution.json')
            signature = execution.get('sha256'); body = {k:v for k,v in execution.items() if k != 'sha256'}
            require(signature == canonical_model_sha256(body), 'recorded_execution_signature')
            records = [r for r in execution['artifacts'] if r['path'] == self.path.name]
            require(len(records) == 1, 'recorded_container_artifact_missing')
            digest = hashlib.sha256()
            with self.path.open('rb') as stream:
                for block in iter(lambda: stream.read(1048576), b''):
                    digest.update(block)
            require(records[0]['bytes'] == self.identity[2] and records[0]['sha256'] == digest.hexdigest(),
                    'recorded_container_artifact_changed')
            from .recording_index import VerificationIndex
            schemas, checksums = {}, VerificationIndex()
            with self.path.open('rb') as stream:
                for record in iter_trace_records(stream):
                    if record['kind'] == 'frame_integrity':
                        require(maximum_index_entries is None or checksums.count < maximum_index_entries,
                                'recorded_verification_index_budget')
                        checksums.append(record['sequence'],record['checksum'])
                    elif record['kind'] == 'record' and record['type'] == 2:
                        schemas[record['stream']] = record['value']
                    elif record['kind'] == 'record' and record['type'] == 3:
                        checksums.begin_trial(record['trial'])
                    elif record['kind'] == 'record' and record['type'] == 7 and isinstance(record['value'].get('packet'), dict):
                        checksums.packet(record['stream'],record['trial'],canonical_model_sha256(record['value']['packet']))
            checksums.seal()
            require(_identity(self.path) == self.identity, 'recorded_container_changed_during_verification')
            entry = verified[self.path] = self.identity, schemas, checksums
        require(entry[0] == self.identity, 'recorded_container_changed')
        self.schemas, self.checksums = entry[1:]
        require(self.reference['stream'] in self.schemas, 'recorded_schema_missing')
        require(self.checksums.get_packet((self.reference['stream'], self.reference['trial'])) == canonical_model_sha256(packet),
                'recorded_observation_packet_changed')

    def __len__(self):
        return self.count

    def __iter__(self):
        require(_identity(self.path) == self.identity, 'recorded_container_changed')
        with self.path.open('rb') as stream:
            for index, sample in enumerate(iter_recognition_samples(stream, self.reference,
                    self.schemas[self.reference['stream']], self.packet, self.checksums)):
                self.cache[index] = copy.deepcopy(sample)
                for old in list(self.cache):
                    if old not in (index-1,index):
                        del self.cache[old]
                yield sample
        require(_identity(self.path) == self.identity, 'recorded_container_changed')

    def __getitem__(self, index):
        require(_identity(self.path) == self.identity, 'recorded_container_changed')
        if isinstance(index, slice):
            start, stop, step = index.indices(self.count)
            wanted = range(start, stop, step)
            return [self[i] for i in wanted]
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError(index)
        if index in self.cache:
            return copy.deepcopy(self.cache[index])
        for i, sample in enumerate(self):
            if i == index:
                return sample
        raise IndexError(index)

    def __eq__(self, other):
        return isinstance(other, list) and len(self) == len(other) and all(a == b for a,b in zip(self, other))

    def __ne__(self, other):
        return not self == other

    def __deepcopy__(self, memo):
        return self

    def _readonly(self, *args, **kwargs):
        raise TypeError('recorded_frames_are_read_only')

    append = extend = insert = pop = remove = clear = sort = reverse = _readonly
    __setitem__ = __delitem__ = __iadd__ = __imul__ = _readonly


def load_recorded_observation(path, *, verified=None, proof_source=None, request_duration=None):
    path=Path(path)
    if path.is_file():
        path=path.resolve(strict=True)
        return _load_recorded_observation(path,verified=verified,container_root=path.parent,
                                          proof_source=proof_source,request_duration=request_duration)
    from .artifact_context import artifact_scope,_logical_path
    with artifact_scope(path) as scope:
        require(scope is not None,'recorded_observation_missing')
        return _load_recorded_observation(_logical_path(path),verified=verified,container_root=scope.root,
                                          proof_source=proof_source,request_duration=request_duration)


def _load_recorded_observation(path,*,verified,container_root,proof_source=None,request_duration=None):
    return decode_recorded_observation(load(path),verified=verified,container_root=container_root,
                                       proof_source=proof_source,request_duration=request_duration)


def decode_recorded_observation(packet,*,verified=None,container_root=None,proof_source=None,request_duration=None):
    """One observation interface for inline, local and content-addressed rows."""
    if packet.get('schema_version') != 3 or packet.get('kind') != 'native_recognition_trial':
        return packet
    from .recognition_trial_evidence import FIELDS
    version = packet.get('source_observation_schema')
    require(type(version) is int and version in (1, 2), 'unknown_recorded_recognition_source_schema')
    expected = (FIELDS-{'samples'}) | {'source_observation_schema', 'samples_ref', 'sample_count'}
    if version == 2:
        expected |= {'threshold_potential_source'}
    require(set(packet) == expected, 'recorded_recognition_fields')
    reference = packet['samples_ref']
    if type(reference) is dict and reference.get('schema_version') == 2:
        require(proof_source is not None and callable(getattr(proof_source,'resolve',None)) and request_duration is not None,
                'recorded_recognition_proof_source_required')
        return proof_source.resolve(packet,request_duration)
    require(type(reference) is dict and set(reference) == {'kind','schema_version','container','stream','trial',
            'channels','offset','sequence','preceding_raw_bytes'} and
            reference['kind'] == 'nmsdk_recorded_recognition_samples' and
            type(reference['schema_version']) is int and reference['schema_version'] == 1,
            'recorded_recognition_reference')
    for key in ('stream','trial','channels','offset','sequence','preceding_raw_bytes'):
        require(type(reference[key]) is int and 0 <= reference[key] <= 2**53-1, 'recorded_reference_integer')
    require(reference['stream'] > 0 and reference['trial'] > 0 and reference['channels'] > 0 and
            reference['offset'] >= 8 and type(packet['sample_count']) is int and
            0 <= packet['sample_count'] <= packet['maximum_samples'], 'recorded_recognition_count')
    name = reference['container']
    require(container_root is not None,'recorded_container_root_required')
    container_root=Path(container_root).resolve(strict=True)
    require(type(name) is str and name and '\\' not in name and ':' not in name and
            not PurePosixPath(name).is_absolute() and all(p not in ('', '.', '..') for p in name.split('/')),
            'recorded_container_path')
    container = (container_root/name).resolve(strict=True)
    require(container.is_relative_to(container_root), 'recorded_container_escape')
    frames = RecordedFrames(container, packet, {} if verified is None else verified)
    result = {k:v for k,v in packet.items() if k not in ('source_observation_schema','samples_ref','sample_count')}
    result['schema_version'] = version
    result['samples'] = frames
    return result
