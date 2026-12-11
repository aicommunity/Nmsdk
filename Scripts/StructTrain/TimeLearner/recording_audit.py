"""Integrity and scope checks for opt-in recording outputs; no physical verdict."""
import hashlib
from pathlib import Path
import re

from .native_evidence import load, require, count
from .recording_policy import unwrap_job
from .trace_io import iter_trace_records


def validate_capture_digest(document, *, recognition):
    """Check auxiliary capture metadata; this does not assert an A/B verdict."""
    from .model_identity import canonical_model_sha256
    fields={'kind','schema_version','encoding','samples','trials',
            'captured_before_text_export','sha256_samples','sha256'}
    if not recognition:fields.add('soma_channels')
    require(type(document) is dict and set(document)==fields,'recording_capture_schema')
    require(document['sha256']==canonical_model_sha256({k:v for k,v in document.items() if k!='sha256'}),
            'recording_capture_signature')
    require(document['kind']==('nmsdk_recognition_capture_digest' if recognition else 'nmsdk_probe_capture_digest')
            and type(document['schema_version']) is int and document['schema_version']==1
            and document['encoding']==('recognition-trials-counted-utf8-binary64-le-v1' if recognition
                else 'trial-u64-time-stimulus-soma-binary64-le-v1')
            and document['captured_before_text_export'] is True
            and type(document['sha256_samples']) is str
            and re.fullmatch('[0-9a-f]{64}',document['sha256_samples']), 'recording_capture_schema')
    count(document['samples']);count(document['trials'])
    if not recognition:require(0<=count(document['soma_channels'])<=10000,'recording_capture_channel_budget')
    return document


def audit_recording_artifacts(directory, execution):
    from contextlib import ExitStack
    from .artifact_context import artifact_scope
    with ExitStack() as scopes:
        scope=scopes.enter_context(artifact_scope(directory)) if (Path(directory)/'execution.json').is_file() else None
        return _audit_recording_artifacts(directory,execution,scope,scopes)


def _audit_recording_artifacts(directory, execution, scope, scopes):
    directory = Path(directory).resolve(strict=True)
    envelope = load(directory/'recording-envelope.json')
    job, policy = unwrap_job(envelope,['recording-envelope-v1','nmrec-v1','legacy-recording-v1','addressed-component-numeric-v1'])
    require(load(directory/'job.json') == job and execution['job_sha256'] == job['sha256'],
            'recording_execution_job_changed')
    legacy=policy['format']=='legacy'
    required = {'recording-envelope.json'} if legacy else {'recording-envelope.json','recording-status.json','recording.nmrec','recording.nmrec.index'}
    records = execution['artifacts']
    require(type(records) is list and all(type(r) is dict and set(r)=={'path','bytes','sha256'} and
            type(r['path']) is str for r in records), 'recording_artifact_schema')
    names = {r['path'] for r in records}
    require(len(names)==len(records) and required<=names,'recording_artifact_closure')
    deferred=[]
    for r in records:
        parts=r['path'].split('/')
        require(all(p not in ('','.','..') for p in parts) and '\\' not in r['path'] and ':' not in r['path']
                and len(parts)<=32 and len(r['path'])<=4096 and not any(ord(c)<32 for c in r['path'])
                and (parts[0]!='model-objects' or re.fullmatch(r'model-objects/[0-9a-f]{64}\.qz',r['path'])),
                'recording_artifact_path')
        path=directory
        for part in parts:
            path=path/part;require(not path.is_symlink(),'recording_artifact_symlink')
        if not path.is_file():
            require(not legacy and not path.exists() and r['path'] not in required,'recording_artifact_not_file')
            deferred.append(r);continue
        require(path.resolve(strict=True).is_relative_to(directory),'recording_artifact_escape')
        digest=hashlib.sha256()
        with path.open('rb') as data:
            for block in iter(lambda:data.read(1048576),b''):
                digest.update(block)
        require(type(r['bytes']) in (int,float) and not isinstance(r['bytes'],bool) and
                r['bytes']==path.stat().st_size and r['sha256']==digest.hexdigest(),'recording_artifact_changed')
    actual=set()
    for path in directory.rglob('*'):
        require(not path.is_symlink(),'recording_artifact_symlink')
        if path.is_file() and path!=directory/'execution.json':
            actual.add(path.relative_to(directory).as_posix())
    require(required<=actual,'recording_artifact_closure')
    input_metadata=set()
    for name in names.intersection({'recognition-capture.json','baseline_trial_capture.json',
            'probe_trial_capture.json','train_stopped_trial_capture.json','train_state_trial_capture.json'}):
        validate_capture_digest(load(directory/name),recognition=name=='recognition-capture.json')
        input_metadata.add(name)
    if 'recording-input.json' in names:
        from .recording_source_jobs import validate_input_provenance
        validate_input_provenance(load(directory/'recording-input.json'))
        input_metadata.add('recording-input.json')
    if legacy:
        require(actual==names,'recording_artifact_closure')
        require(not names.intersection({'recording-status.json','recording.nmrec','recording.nmrec.index'}),
                'legacy_recording_has_binary_artifacts')
        return dict(policy=policy,status=None,auxiliary_paths=sorted({'recording-envelope.json'}|input_metadata),
                    logical_observations=None,scientific_verdict=None)
    status=load(directory/'recording-status.json')
    require(set(status)=={'kind','schema_version','closed','invalid','samples','observations','scientific_verdict'} |
            ({'artifacts'} if 'artifacts' in status else set()) and
            status['kind']=='nmsdk_recording_status' and type(status['schema_version']) is int and status['schema_version']==1 and
            status['closed'] is True and status['invalid'] is False and status['scientific_verdict'] is None,
            'recording_invalid')
    count(status['samples']);count(status['observations']);count(status.get('artifacts',0))
    from .recording_diagnostics import DiagnosticAudit
    diagnostics=DiagnosticAudit(policy)
    enabled=bool(policy['diagnostics']['components'])
    require(('recording-diagnostics.json' in names)==enabled,'diagnostic_status_missing_or_unexpected')
    if scope is not None:
        require(scope.root==directory and scope.records=={r['path']:r for r in records},
                'recording_scope_execution_changed')
        resolver=scope.resolver
    else:
        from .artifact_ref import ArtifactResolver
        resolver=ArtifactResolver(directory,[next(r for r in records if r['path']=='recording.nmrec')])
        scopes.callback(resolver.close)
    # ArtifactResolver already checks every frame, semantic closure and member
    # hash while building its disk index. Reuse those facts inside this explicit
    # job scope; physical file SHA checks above still run on every audit call.
    facts=resolver.recording_metadata('recording.nmrec')
    begin,end,summary=facts['begin'],facts['end'],facts['status']
    members=set(resolver.paths('recording.nmrec'))
    require(not members.intersection(actual),'recording_member_file_collision')
    if enabled:
        with (directory/'recording.nmrec').open('rb') as data:
            for record in iter_trace_records(data):diagnostics.consume(record)
    else:
        for stream,schema in resolver.schemas('recording.nmrec'):
            diagnostics.consume(dict(kind='record',type=2,stream=stream,value=schema))
    require(names==actual|members,'recording_artifact_closure')
    if deferred:
        for r in deferred:
            ref=resolver.reference_for(r['path'],'recording.nmrec')
            require(type(r['bytes']) in (int,float) and not isinstance(r['bytes'],bool) and
                    r['bytes']==ref['bytes'] and r['sha256']==ref['sha256'],'recording_member_binding_changed')
    require(begin is not None and begin['recording']==policy and begin['identity']==
            dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']), 'recording_run_identity')
    require(end is not None and end['terminal']==dict(execution=execution['execution']) and
            summary['samples']==status['samples'] and summary['observations']==status['observations'] and
            summary.get('artifacts',0)==status.get('artifacts',0),
            'recording_counters_or_execution_changed')
    extras=required|input_metadata|{n for n in names if n.startswith('model-objects/')}
    if 'recording-objects/index.jsonl' in names:extras.add('recording-objects/index.jsonl')
    if enabled:
        diagnostics.finish(load(directory/'recording-diagnostics.json'));extras.add('recording-diagnostics.json')
    return dict(policy=policy,status=status,auxiliary_paths=sorted(extras),
                logical_observations=summary['observations'],scientific_verdict=None)


def copy_recorded_source(source,destination):
    """Snapshot a complete checked native namespace, including object references."""
    import shutil
    from .model_identity import canonical_model_sha256
    source,destination=Path(source).resolve(strict=True),Path(destination)
    execution=load(source.parent/'execution.json')
    require(execution.get('sha256')==canonical_model_sha256({k:v for k,v in execution.items() if k!='sha256'}),
            'recording_execution_signature')
    audit_recording_artifacts(source.parent,execution)
    require(source.name in {r['path'] for r in execution['artifacts']},'recording_source_not_in_execution')
    destination.mkdir()
    for record in [*execution['artifacts'],dict(path='execution.json')]:
        relative=record['path']; target=destination/relative
        if not (source.parent/relative).is_file():continue # Already verified logical member; copy its container once.
        target.parent.mkdir(parents=True,exist_ok=True)
        with (source.parent/relative).open('rb') as data,target.open('xb') as output:
            shutil.copyfileobj(data,output,1048576)
    require(load(destination/'execution.json')==execution,'recording_execution_changed_during_copy')
    audit_recording_artifacts(destination,execution)
    return destination/source.name
