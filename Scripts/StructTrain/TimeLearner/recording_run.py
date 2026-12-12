"""Opt-in runner bindings. Physical job identity remains the inner signature."""
from pathlib import Path
import re
from .native_evidence import load, require
from .recording_policy import wrap_job, unwrap_job
from .model_identity import canonical_model_sha256

CAPABILITIES = ('recording-envelope-v1', 'nmrec-v1', 'legacy-recording-v1','addressed-component-numeric-v1')
OPERATIONS = frozenset(('train', 'probe', 'evaluate', 'diagnostic-evaluate', 'physical-model-evaluate','calibrate','posttune'))


def binary_recording(directory):
    """The signed policy selects the layout; an envelope alone does not."""
    path=Path(directory)/'recording-envelope.json'
    if not path.is_file():return False
    _,policy=unwrap_job(load(path),CAPABILITIES)
    return policy['format']=='nmrec-v1'


def prepare(job, policy, mode, cli, *, contained, file_source):
    require(mode in OPERATIONS, 'recording_operation_not_supported')
    require(contained, 'recording_requires_contained_process')
    require(not file_source, 'recording_file_source_composition_not_supported')
    envelope = wrap_job(job, policy)
    required=('recording-envelope-v1','legacy-recording-v1' if envelope['recording']['format']=='legacy' else 'nmrec-v1')
    if envelope['recording']['diagnostics']['components']:required+=('addressed-component-numeric-v1',)
    require(all(re.search(r'(?<![A-Za-z0-9_-])'+re.escape(c)+r'(?![A-Za-z0-9_-])',cli['help_text'])
                for c in required), 'runtime_recording_capability_missing')
    return envelope


def summary(directory, job, envelope, *, auditable):
    inner, policy = unwrap_job(envelope, CAPABILITIES)
    require(inner == job, 'recording_inner_job_changed')
    result = dict(effective_policy=policy, envelope_sha256=envelope['sha256'],
        attempt_identity=canonical_model_sha256(dict(job_sha256=job['sha256'],
            recording=policy)), status='unverified', containers=[], indexes=[],
        samples=None, logical_observations=None, scientific_verdict=None)
    failure_path=Path(directory)/'recording-failure.json'
    if failure_path.exists():
        failure=load(failure_path)
        require(set(failure)=={'kind','schema_version','recording_invalid','reason','job_sha256',
                'envelope_sha256','physical_result','scientific_verdict','sha256'} and
                failure['kind']=='nmsdk_recording_failure' and type(failure['schema_version']) is int and
                failure['schema_version']==1 and failure['recording_invalid'] is True and
                type(failure['reason']) is str and bool(failure['reason']) and
                failure['job_sha256']==job['sha256'] and failure['envelope_sha256']==envelope['sha256'] and
                failure['physical_result'] is None and failure['scientific_verdict'] is None and
                canonical_model_sha256({k:v for k,v in failure.items() if k!='sha256'})==failure['sha256'],
                'recording_failure_record_changed')
        require(not auditable,'recording_invalid')
        result.update(status='recording_invalid',diagnostic_reason=failure['reason'])
    if auditable:
        from .recording_audit import audit_recording_artifacts
        directory = Path(directory)
        require(load(directory/'recording-envelope.json') == envelope, 'recording_executed_envelope_changed')
        execution = load(directory/'execution.json')
        checked = audit_recording_artifacts(directory, execution)
        if policy['format']=='legacy':
            result['status']='legacy_validated'
            return result
        records = {r['path']: r for r in execution['artifacts']}
        result.update(status='verified', containers=[records['recording.nmrec']],
            indexes=[records['recording.nmrec.index']], samples=checked['status']['samples'],
            logical_observations=checked['logical_observations'])
    return result
