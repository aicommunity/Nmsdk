"""Signed external proof dependencies without changing the inner native job."""
import copy
import re
from contextlib import contextmanager
from .model_identity import canonical_model_sha256
from .recording_members import MemberPaths, check_path
from .recording_policy import unwrap_job

CAPABILITY = 'recording-proof-sources-v1'
RECORDING_CAPABILITIES = ('recording-envelope-v1', 'nmrec-v1', 'legacy-recording-v1', 'addressed-component-numeric-v1')


@contextmanager
def source_job_scope(path, capabilities):
    """Keep explicitly declared proof readers alive through preflight/execution.

    Ordinary signed jobs retain their existing decoder. A source envelope is
    never accepted on the strength of a discovered neighbouring container.
    """
    from pathlib import Path
    from .native_evidence import load
    from .recording_proofs import ProofContext
    supplied_path = Path(path)
    path = supplied_path.resolve(strict=True)
    document = load(path)
    if document.get('kind') != 'timelearner_recorded_source_job':
        yield document, None, None
        return
    _require(not supplied_path.is_symlink(), 'recording_source_job_symlink')
    job, declarations = unwrap_source_job(document, capabilities)
    with ProofContext(path.parent, declarations) as context:
        yield job, context, document


def snapshot_source_envelope(document, root, inputs, *, maximum_bytes):
    """Return a portable signed envelope after checking all copied carriers.

    The caller owns a fresh input directory and its disk reservation. No job
    file is published here; a failed copy remains diagnostic evidence only.
    """
    from pathlib import Path
    job, declarations = unwrap_source_job(document, [CAPABILITY])
    copied = snapshot_sources(root, Path(inputs)/'recording-sources', declarations,
                              maximum_bytes=maximum_bytes)
    for source in copied:
        source['container']['path'] = 'recording-sources/'+source['container']['path']
    return wrap_source_job(job, copied)


def bind_input_summary(directory, summary, envelope, *, auditable, expected_input_path):
    """Bind input storage identity separately from the physical inner job."""
    from pathlib import Path
    from .native_evidence import load
    _, sources = unwrap_source_job(envelope, [CAPABILITY])
    if auditable:
        provenance=validate_input_provenance(load(Path(directory)/'recording-input.json'), envelope=envelope)
        _require(provenance['original_input_path']==expected_input_path,'recording_input_process_path_changed')
    return {**summary, 'input_sources': sources, 'source_envelope_sha256': envelope['sha256'],
            'attempt_identity': canonical_model_sha256(dict(recording_attempt=summary['attempt_identity'],
                                                         source_envelope_sha256=envelope['sha256']))}


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _signed(value):
    body = {k: v for k, v in value.items() if k != 'sha256'}
    return {**body, 'sha256': canonical_model_sha256(body)}


def _count(value):
    _require(type(value) is int and 1 <= value <= 2**53-1, 'recording_source_integer')
    return value


def _digest(value):
    _require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'recording_source_digest')


def _inner(job):
    _require(type(job) is dict and _signed(job) == job, 'recording_source_inner_signature')
    if job.get('kind') == 'timelearner_recorded_job':
        unwrap_job(job, RECORDING_CAPABILITIES)
    else:
        _require(type(job.get('kind')) is str and job['kind'].startswith('timelearner_native_'),
                 'recording_source_inner_kind')


def validate_sources(sources):
    _require(type(sources) is list and 1 <= len(sources) <= 64, 'recording_source_count')
    ids = MemberPaths()
    try:
        for source in sources:
            _require(type(source) is dict and set(source) == {'container', 'index', 'maximum_index_bytes', 'content_ids'},
                     'recording_source_fields')
            for name in ('container', 'index'):
                reference = source[name]
                _require(type(reference) is dict and set(reference) == {'path', 'bytes', 'sha256'}, 'recording_source_reference')
                check_path(reference['path'])
                _count(reference['bytes'])
                _digest(reference['sha256'])
            _require(source['index']['path'] == 'recording-objects/index.jsonl' and
                     source['index']['bytes'] <= _count(source['maximum_index_bytes']) <= 1024**3,
                     'recording_source_index_budget')
            _require(type(source['content_ids']) is list and bool(source['content_ids']), 'recording_source_content_ids')
            for content in source['content_ids']:
                _digest(content)
                ids.add(content)
        return copy.deepcopy(sources)
    finally:
        ids.close()


def wrap_source_job(job, sources):
    _inner(job)
    return _signed(dict(kind='timelearner_recorded_source_job', schema_version=1,
                        job=copy.deepcopy(job), recording_sources=validate_sources(sources)))


def unwrap_source_job(document, capabilities):
    _require(CAPABILITY in capabilities, 'recording_source_context_capability_required')
    _require(type(document) is dict and set(document) == {'kind', 'schema_version', 'job', 'recording_sources', 'sha256'} and
             document['kind'] == 'timelearner_recorded_source_job' and type(document['schema_version']) is int and
             document['schema_version'] == 1, 'recording_source_job_schema')
    _require(_signed(document) == document, 'recording_source_job_digest')
    _inner(document['job'])
    return copy.deepcopy(document['job']), validate_sources(document['recording_sources'])


def validate_input_provenance(document, *, envelope=None):
    """Check provenance bytes/shape; source content and science need a resolver."""
    from pathlib import PurePosixPath, PureWindowsPath
    _require(type(document) is dict and set(document) == {'kind', 'schema_version', 'source_job_sha256',
             'original_input_path', 'recording_sources', 'sha256'} and
             document['kind'] == 'timelearner_recording_input_context' and
             type(document['schema_version']) is int and document['schema_version'] == 1,
             'recording_input_provenance_schema')
    _require(_signed(document) == document, 'recording_input_provenance_digest')
    _digest(document['source_job_sha256'])
    path = document['original_input_path']
    _require(type(path) is str and bool(path) and len(path.encode('utf-8')) <= 32768 and
             not any(ord(c) < 32 for c in path) and
             (PurePosixPath(path).is_absolute() or PureWindowsPath(path).is_absolute()),
             'recording_input_provenance_path')
    validate_sources(document['recording_sources'])
    if envelope is not None:
        _, sources = unwrap_source_job(envelope, [CAPABILITY])
        _require(document['source_job_sha256'] == envelope['sha256'] and
                 document['recording_sources'] == sources, 'recording_input_provenance_binding_changed')
    return copy.deepcopy(document)


def snapshot_sources(root, destination, sources, *, maximum_bytes):
    """Copy explicit proof carriers to a fresh portable namespace, checking bytes.

    The caller reserves disk and owns the process. A failure leaves its fresh
    directory for diagnosis; no signed job or successful receipt is published.
    Index paths identify logical members and remain relative to each carrier.
    """
    import hashlib
    import os
    from pathlib import Path
    from .recording_proofs import ProofContext
    sources = validate_sources(sources)
    _require(type(maximum_bytes) is int and maximum_bytes > 0, 'recording_source_copy_budget')
    root = Path(root).resolve(strict=True)
    destination = Path(destination)
    _require(not destination.exists() and not destination.is_symlink(), 'recording_source_destination_exists')
    carriers = {}
    for source in sources:
        record = source['container']
        previous = carriers.setdefault(record['sha256'], record['bytes'])
        _require(previous == record['bytes'], 'recording_source_size_conflict')
    _require(sum(carriers.values()) <= maximum_bytes, 'recording_source_copy_budget')
    destination.mkdir()
    copied = set()
    for source in sources:
        record = source['container']
        path = root
        for part in record['path'].split('/'):
            path = path/part
            _require(not path.is_symlink(), 'recording_source_symlink')
        _require(path.is_file() and path.resolve(strict=True).is_relative_to(root), 'recording_source_missing')
        target = destination/(record['sha256']+'.nmrec')
        digest, size = hashlib.sha256(), 0
        path_before = path.stat()
        # Check every declared path, including aliases of an already copied
        # carrier; a matching digest elsewhere never excuses a damaged source.
        with path.open('rb') as data:
            before = os.fstat(data.fileno())
            _require(before.st_size == record['bytes'], 'recording_source_bytes_changed')
            output = target.open('xb') if record['sha256'] not in copied else None
            try:
                for block in iter(lambda: data.read(1048576), b''):
                    size += len(block)
                    _require(size <= record['bytes'], 'recording_source_bytes_changed')
                    digest.update(block)
                    if output is not None:
                        _require(output.write(block) == len(block), 'recording_source_short_write')
                after = os.fstat(data.fileno())
                _require(size == record['bytes'] and digest.hexdigest() == record['sha256'] and
                         all(getattr(before, k) == getattr(after, k) for k in
                             ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')),
                         'recording_source_bytes_changed')
                _require(not path.is_symlink() and path.is_file(), 'recording_source_bytes_changed')
                path_after = path.stat()
                _require(all(getattr(path_before, k) == getattr(path_after, k) for k in
                             ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')),
                         'recording_source_bytes_changed')
            finally:
                if output is not None:
                    output.close()
        copied.add(record['sha256'])
        record['path'] = target.name
    # Validate the copied container, member index and every declared content ID.
    # No observation, scientific verdict or physical result is inferred here.
    with ProofContext(destination, sources):
        pass
    return sources
