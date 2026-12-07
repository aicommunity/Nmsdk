"""Integrity and scope checks for opt-in recording outputs; no physical verdict."""
import hashlib
from pathlib import Path
import re

from .native_evidence import load, require
from .recording_policy import unwrap_job
from .trace_io import iter_trace_records


def audit_recording_artifacts(directory, execution):
    directory = Path(directory).resolve(strict=True)
    envelope = load(directory/'recording-envelope.json')
    job, policy = unwrap_job(envelope,['recording-envelope-v1','nmrec-v1'])
    require(load(directory/'job.json') == job and execution['job_sha256'] == job['sha256'],
            'recording_execution_job_changed')
    required = {'recording-envelope.json','recording-status.json','recording.nmrec','recording.nmrec.index'}
    records = execution['artifacts']
    require(type(records) is list and all(type(r) is dict and set(r)=={'path','bytes','sha256'} and
            type(r['path']) is str for r in records), 'recording_artifact_schema')
    names = {r['path'] for r in records}
    require(len(names)==len(records) and required<=names,'recording_artifact_closure')
    for r in records:
        parts=r['path'].split('/')
        require(all(p not in ('','.','..') for p in parts) and '\\' not in r['path'] and ':' not in r['path']
                and len(parts)<=32 and len(r['path'])<=4096 and not any(ord(c)<32 for c in r['path'])
                and (parts[0]!='model-objects' or re.fullmatch(r'model-objects/[0-9a-f]{64}\.qz',r['path'])),
                'recording_artifact_path')
        path=directory
        for part in parts:
            path=path/part;require(not path.is_symlink(),'recording_artifact_symlink')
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
    require(names==actual,'recording_artifact_closure')
    status=load(directory/'recording-status.json')
    require(set(status)=={'kind','schema_version','closed','invalid','samples','observations','scientific_verdict'} and
            status['kind']=='nmsdk_recording_status' and type(status['schema_version']) is int and status['schema_version']==1 and
            status['closed'] is True and status['invalid'] is False and status['scientific_verdict'] is None,
            'recording_invalid')
    begin=end=summary=None
    with (directory/'recording.nmrec').open('rb') as data:
        for record in iter_trace_records(data):
            if record['kind']=='record' and record['type']==1:
                if begin is None:
                    begin=record['value']
                else:
                    end=record['value']
            elif record['kind']=='recording_status':
                summary=record
    require(begin is not None and begin['recording']==policy and begin['identity']==
            dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']), 'recording_run_identity')
    require(end is not None and end['terminal']==dict(execution=execution['execution']) and
            summary['samples']==status['samples'] and summary['observations']==status['observations'],
            'recording_counters_or_execution_changed')
    extras=required|{n for n in names if n.startswith('model-objects/')}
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
        relative=record['path']; target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True)
        with (source.parent/relative).open('rb') as data,target.open('xb') as output:
            shutil.copyfileobj(data,output,1048576)
    require(load(destination/'execution.json')==execution,'recording_execution_changed_during_copy')
    audit_recording_artifacts(destination,execution)
    return destination/source.name
