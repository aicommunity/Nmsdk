"""Signed external proof dependencies without changing the inner native job."""
import copy
import re
from .model_identity import canonical_model_sha256
from .recording_members import MemberPaths, check_path
from .recording_policy import unwrap_job

CAPABILITY = 'recording-proof-sources-v1'
RECORDING_CAPABILITIES = ('recording-envelope-v1', 'nmrec-v1', 'legacy-recording-v1', 'addressed-component-numeric-v1')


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
