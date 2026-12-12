"""Strict opt-in recording declarations; legacy jobs are never rewritten."""
import copy
import math
from .model_identity import canonical_model_sha256


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def default_policy():
    return dict(kind='nmsdk_recording_policy', schema_version=1, format='nmrec-v1',
                codec='deflate-1', chunk_bytes=1048576, buffer_bytes=8388608,
                mandatory_trace=True, events=True, boundary_snapshots=True,
                diagnostics=dict(components=[], maximum_bytes=0, maximum_model_seconds=0.))


def legacy_policy():
    """Explicit rollback for a fresh attempt, preserving the inner job bytes."""
    policy=default_policy()
    policy.update(format='legacy',codec='none',chunk_bytes=0,buffer_bytes=0)
    return policy


def validate_policy(policy):
    expected = default_policy()
    _require(type(policy) is dict and set(policy) == set(expected), 'recording_policy_fields')
    legacy=policy['format']=='legacy'
    if legacy:expected=legacy_policy()
    for key in ('kind', 'schema_version', 'format', 'codec'):
        _require(type(policy[key]) is type(expected[key]) and policy[key] == expected[key],
                 'unsupported_recording_' + key)
    for key in ('mandatory_trace', 'events', 'boundary_snapshots'):
        _require(policy[key] is True, 'required_recording_disabled:' + key)
    _require(type(policy['chunk_bytes']) is int and (policy['chunk_bytes']==0 if legacy else 4096 <= policy['chunk_bytes'] <= 1048576),
             'recording_chunk_limit')
    _require(type(policy['buffer_bytes']) is int and
             (policy['buffer_bytes']==0 if legacy else 4 * policy['chunk_bytes'] <= policy['buffer_bytes'] <= 8388608),
             'recording_buffer_limit')
    diagnostic = policy['diagnostics']
    _require(type(diagnostic) is dict and set(diagnostic) == set(expected['diagnostics']),
             'recording_diagnostic_fields')
    paths = diagnostic['components']
    _require(type(paths) is list and all(type(p) is str and p.strip() and
             not any(ord(c) < 32 for c in p) for p in paths) and len(paths) == len(set(paths)),
             'recording_diagnostic_components')
    _require(len(paths)<=256 and all(len(p.encode('utf-8'))<=4096 for p in paths) and
             sum(len(p.encode('utf-8')) for p in paths)<=65536, 'recording_component_metadata_budget')
    size, duration = diagnostic['maximum_bytes'], diagnostic['maximum_model_seconds']
    _require(type(size) is int and 0 <= size <= 2**53-1 and
             type(duration) in (int, float) and math.isfinite(duration) and duration >= 0,
             'recording_diagnostic_budget')
    _require((bool(paths) and size > 0 and duration > 0) or
             (not paths and size == 0 and duration == 0), 'recording_diagnostic_budget_required')
    _require(not legacy or not paths,'legacy_recording_diagnostics_not_supported')
    return copy.deepcopy(policy)


def _signed(document):
    body = {k: v for k, v in document.items() if k != 'sha256'}
    return {**body, 'sha256': canonical_model_sha256(body)}


def wrap_job(job, policy=None):
    _require(type(job) is dict and type(job.get('kind')) is str and
             job['kind'].startswith('timelearner_native_') and _signed(job) == job,
             'recording_requires_signed_native_job')
    return _signed(dict(kind='timelearner_recorded_job', schema_version=1,
                        job=copy.deepcopy(job), recording=validate_policy(
                            default_policy() if policy is None else policy)))


def unwrap_job(document, capabilities):
    _require(type(document) is dict and set(document) ==
             {'kind', 'schema_version', 'job', 'recording', 'sha256'} and
             document['kind'] == 'timelearner_recorded_job' and
             type(document['schema_version']) is int and document['schema_version'] == 1,
             'unsupported_recording_envelope')
    _require(_signed(document) == document, 'recording_envelope_digest_mismatch')
    policy=validate_policy(document['recording'])
    required={'recording-envelope-v1','legacy-recording-v1' if policy['format']=='legacy' else 'nmrec-v1'}
    if policy['diagnostics']['components']:required.add('addressed-component-numeric-v1')
    _require(required <= set(capabilities),
             'runtime_recording_capability_missing')
    expected = wrap_job(document['job'], document['recording'])
    _require(expected == document, 'invalid_recording_envelope')
    return copy.deepcopy(document['job']), validate_policy(document['recording'])
