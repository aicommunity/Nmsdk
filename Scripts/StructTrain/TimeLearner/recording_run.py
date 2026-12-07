"""Opt-in runner bindings. Physical job identity remains the inner signature."""
from pathlib import Path
from .native_evidence import load, require
from .recording_policy import wrap_job, unwrap_job
from .model_identity import canonical_model_sha256

CAPABILITIES = ('recording-envelope-v1', 'nmrec-v1')
OPERATIONS = frozenset(('train', 'probe', 'evaluate', 'diagnostic-evaluate', 'physical-model-evaluate'))


def prepare(job, policy, mode, cli, *, contained, file_source):
    require(mode in OPERATIONS, 'recording_operation_not_supported')
    require(contained, 'recording_requires_contained_process')
    require(not file_source, 'recording_file_source_composition_not_supported')
    require(all(c in cli['help_text'] for c in CAPABILITIES), 'runtime_recording_capability_missing')
    envelope = wrap_job(job, policy)
    require(not envelope['recording']['diagnostics']['components'],
            'addressed_component_recording_not_yet_supported')
    return envelope


def summary(directory, job, envelope, *, auditable):
    inner, policy = unwrap_job(envelope, CAPABILITIES)
    require(inner == job, 'recording_inner_job_changed')
    result = dict(effective_policy=policy, envelope_sha256=envelope['sha256'],
        attempt_identity=canonical_model_sha256(dict(job_sha256=job['sha256'],
            recording=policy)), status='unverified', containers=[], indexes=[],
        samples=None, logical_observations=None, scientific_verdict=None)
    if auditable:
        from .recording_audit import audit_recording_artifacts
        directory = Path(directory)
        require(load(directory/'recording-envelope.json') == envelope, 'recording_executed_envelope_changed')
        execution = load(directory/'execution.json')
        checked = audit_recording_artifacts(directory, execution)
        records = {r['path']: r for r in execution['artifacts']}
        result.update(status='verified', containers=[records['recording.nmrec']],
            indexes=[records['recording.nmrec.index']], samples=checked['status']['samples'],
            logical_observations=checked['logical_observations'])
    return result
