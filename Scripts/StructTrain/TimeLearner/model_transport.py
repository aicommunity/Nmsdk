"""Lossless JSON object factoring. Native import remains the validity authority.

Object digests cover exact producer serialization, not semantic model identity.
Original text remains in R0; this is a new transport representation.
"""
import base64
import copy
import hashlib
import json
import re
import struct
import zlib
import io
from pathlib import Path

from .native_evidence import require, parse_json_bytes

BOUNDARIES = frozenset(('native_xml', 'identity', 'class_definitions',
                        'storage_images', 'primary_blobs', 'graph'))
MAX_OBJECT = 256 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MAX_REFERENCES = 4096


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':'), sort_keys=True).encode('utf-8')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _safe_object(root, relative):
    require(type(relative) is str and re.fullmatch(r'model-objects/[0-9a-f]{64}\.qz', relative),
            'model_transport_object_path')
    result = root
    for part in relative.split('/'):
        result = result / part
        require(not result.is_symlink(), 'model_transport_symlink')
    require(result.resolve().is_relative_to(root.resolve()), 'model_transport_escape')
    return result


def write_model_transport(value, directory, *, minimum_bytes=4096, object_sink=None):
    """Return a transport envelope; reuse exact existing objects in this job only."""
    require(type(value) is dict, 'model_transport_object_required')
    root = Path(directory)
    require(not root.is_symlink(), 'model_transport_symlink')
    objects = root / 'model-objects'
    require(not objects.is_symlink(), 'model_transport_symlink')
    if object_sink is None:objects.mkdir(exist_ok=True)
    else:require(callable(object_sink),'model_transport_sink')
    refs = []

    def store(item):
        raw = _json({'value': item})
        require(len(raw) <= MAX_OBJECT, 'model_transport_object_budget')
        digest = _sha(raw)
        compressed = struct.pack('>I', len(raw)) + zlib.compress(raw, 1)
        name = f'model-objects/{digest}.qz'
        if object_sink is not None:
            artifact=object_sink(name,compressed)
            return dict(path=name,bytes=len(raw),sha256=digest,stored_bytes=len(compressed),
                        stored_sha256=_sha(compressed),artifact=artifact)
        path = _safe_object(root, name)
        if path.exists():
            length=path.stat().st_size
            require(0<length<=MAX_OBJECT+1024*1024,'model_transport_object_budget')
            with path.open('rb') as stream:existing=stream.read(length+1)
            require(len(existing)==length and path.stat().st_size==length,'model_transport_object_changed')
            require(len(existing)>=4 and struct.unpack('>I',existing[:4])[0]==len(raw),
                    'model_transport_object_collision')
            decoder=zlib.decompressobj()
            decoded=decoder.decompress(existing[4:],len(raw)+1)
            require(decoded==raw and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
                    'model_transport_object_collision')
            compressed=existing
        else:
            with path.open('xb') as stream:
                require(stream.write(compressed) == len(compressed), 'model_transport_short_write')
                stream.flush()
        return dict(path=name, bytes=len(raw), sha256=digest,
                    stored_bytes=len(compressed), stored_sha256=_sha(compressed))

    def visit(item, path=()):
        require(len(path) <= 128, 'model_transport_depth_budget')
        if isinstance(item, dict):
            result = {}
            for key, child in item.items():
                if key in BOUNDARIES and len(_json({'value': child})) >= minimum_bytes:
                    require(len(refs) < MAX_REFERENCES, 'model_transport_reference_budget')
                    refs.append(dict(path=list(path+(key,)), object=store(child)))
                    result[key] = None
                else:
                    result[key] = visit(child, path+(key,))
            return result
        if isinstance(item, list):
            return [visit(child, path+(i,)) for i, child in enumerate(item)]
        return item

    skeleton = visit(value)
    payload = _json(dict(root=store(skeleton), references=refs, source_sha256=value.get('sha256')))
    return dict(kind='nmsdk_model_transport', schema_version=2 if object_sink is not None else 1,
                payload_base64=base64.b64encode(payload).decode('ascii'), payload_sha256=_sha(payload))


class ModelObjectEmitter:
    """One job-scoped, disk-backed dictionary; stores exact objects once."""
    def __init__(self,session):
        from .recording_members import MemberPaths
        self.session=session;self.paths=MemberPaths()
        self.paths.database.execute('CREATE TABLE objects(name TEXT PRIMARY KEY,reference TEXT)')

    def __enter__(self):return self
    def __exit__(self,*args):self.paths.close()

    def __call__(self,name,raw):
        sha=_sha(raw);found=self.paths.database.execute('SELECT reference FROM objects WHERE name=?',(name,)).fetchone()
        if found is not None:
            ref=json.loads(found[0]);require(ref['bytes']==len(raw) and ref['sha256']==sha,
                                          'model_object_stored_representation_changed');return ref
        member=self.session.append_member(name,io.BytesIO(raw),len(raw),sha,'model_object')
        ref=dict(kind='nmsdk_artifact_ref',schema_version=1,storage='nmrec-member',container='recording.nmrec',**member)
        self.paths.database.execute('INSERT INTO objects VALUES(?,?)',(name,json.dumps(ref)))
        return ref


def resolve_model_transport(envelope, directory):
    if envelope.get('schema_version') != 2:
        return _resolve_model_transport(envelope,directory,None)
    from .artifact_context import artifact_scope
    from .artifact_ref import ArtifactResolver
    from .runtime import file_record
    with artifact_scope(directory) as scope:
        owned=scope is None
        if owned:
            path=Path(directory)/'recording.nmrec';record=file_record(path)
            resolver=ArtifactResolver(directory,[dict(path=path.name,bytes=record['size'],sha256=record['sha256'])])
        else:resolver=scope.resolver
        try:return _resolve_model_transport(envelope,directory,resolver)
        finally:
            if owned:resolver.close()


def _resolve_model_transport(envelope, directory, resolver):
    require(set(envelope) == {'kind','schema_version','payload_base64','payload_sha256'} and
            envelope['kind'] == 'nmsdk_model_transport' and type(envelope['schema_version']) is int and
            envelope['schema_version'] in (1,2), 'model_transport_schema')
    require(type(envelope['payload_base64']) is str and len(envelope['payload_base64']) <= 16*1024*1024,
            'model_transport_metadata_budget')
    try:
        raw = base64.b64decode(envelope['payload_base64'], validate=True)
    except (ValueError, TypeError) as error:
        raise ValueError('model_transport_base64') from error
    require(_sha(raw) == envelope['payload_sha256'], 'model_transport_metadata_changed')
    metadata = parse_json_bytes(raw)
    require(type(metadata) is dict and set(metadata) == {'root','references','source_sha256'} and
            type(metadata['references']) is list and len(metadata['references']) <= MAX_REFERENCES,
            'model_transport_metadata')
    root = Path(directory)
    cache, used, total = {}, set(), 0

    def restore(reference):
        nonlocal total
        packed=envelope['schema_version']==2
        require(type(reference) is dict and set(reference) ==
                {'path','bytes','sha256','stored_bytes','stored_sha256'}|({'artifact'} if packed else set()), 'model_transport_reference')
        for key in ('sha256','stored_sha256'):
            require(type(reference[key]) is str and re.fullmatch('[0-9a-f]{64}', reference[key]),
                    'model_transport_digest')
        for key in ('bytes','stored_bytes'):
            require(type(reference[key]) is int and 0 < reference[key] <= MAX_OBJECT+1024*1024,
                    'model_transport_size')
        require(reference['bytes'] <= MAX_OBJECT and
                reference['path'] == f"model-objects/{reference['sha256']}.qz", 'model_transport_object_name')
        name = reference['path']
        total += reference['bytes']
        require(total <= MAX_TOTAL, 'model_transport_total_budget')
        if name in cache:
            require(cache[name][0] == reference, 'model_transport_reference_changed')
            return copy.deepcopy(cache[name][1])
        path = _safe_object(root, name)
        if packed:
            artifact=reference['artifact']
            require(type(artifact) is dict and artifact.get('container')=='recording.nmrec' and
                    artifact.get('path')==name and artifact.get('bytes')==reference['stored_bytes'] and
                    artifact.get('sha256')==reference['stored_sha256'] and artifact.get('source_status')=='model_object',
                    'model_transport_artifact')
            compressed=resolver.read_bytes(artifact,maximum_bytes=reference['stored_bytes'])
        else:
            with path.open('rb') as stream:
                require(path.stat().st_size == reference['stored_bytes'], 'model_transport_stored_size')
                compressed = stream.read(reference['stored_bytes']+1)
        require(len(compressed) == reference['stored_bytes'] and _sha(compressed) == reference['stored_sha256'],
                'model_transport_stored_digest')
        require(len(compressed) >= 4 and struct.unpack('>I', compressed[:4])[0] == reference['bytes'],
                'model_transport_uncompressed_size')
        decoder = zlib.decompressobj()
        decoded = decoder.decompress(compressed[4:], reference['bytes']+1)
        require(len(decoded) == reference['bytes'] and decoder.eof and not decoder.unused_data and
                not decoder.unconsumed_tail and _sha(decoded) == reference['sha256'],
                'model_transport_object_digest')
        item = parse_json_bytes(decoded)
        require(type(item) is dict and set(item) == {'value'}, 'model_transport_object_value')
        cache[name] = dict(reference), item['value']
        return copy.deepcopy(item['value'])

    result = restore(metadata['root'])
    require(type(result) is dict, 'model_transport_root')
    for entry in metadata['references']:
        require(type(entry) is dict and set(entry) == {'path','object'} and type(entry['path']) is list and
                0 < len(entry['path']) <= 128 and all(type(p) is str or type(p) is int and p >= 0
                for p in entry['path']), 'model_transport_field_path')
        path = tuple(entry['path'])
        require(path not in used and not any(path[:i] in used for i in range(1,len(path))) and
                not any(p[:len(path)] == path for p in used), 'model_transport_overlapping_path')
        used.add(path)
        parent = result
        for part in path[:-1]:
            require(type(parent) is dict and type(part) is str and part in parent or
                    type(parent) is list and type(part) is int and part < len(parent),
                    'model_transport_missing_path')
            parent = parent[part]
        key = path[-1]
        require(type(parent) is dict and type(key) is str and key in parent or
                type(parent) is list and type(key) is int and key < len(parent), 'model_transport_missing_path')
        require(parent[key] is None, 'model_transport_nonempty_slot')
        parent[key] = restore(entry['object'])
    require(result.get('sha256') == metadata['source_sha256'], 'model_transport_source_changed')
    return result
