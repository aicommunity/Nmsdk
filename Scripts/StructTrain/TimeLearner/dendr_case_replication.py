"""Bounded .14 management transfer of closed case objects and exact inputs.

No scientific DATA decoder and no source deletion. A missing optional replica
is recorded; wrong study/storage identities remain errors.
"""
import hashlib
import json
from pathlib import Path
import shutil

from .external_archive import validate_reference
from .native_evidence import load,require
from .study_archive import replicate

GIB=1024**3


def copy_exact(source,destination):
    raw=source.read_bytes();destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():require(destination.read_bytes()==raw,'case_replication_existing_input_changed')
    else:
        with destination.open('xb') as stream:stream.write(raw)
        require(destination.read_bytes()==raw,'case_replication_input_copy_incomplete')


def replicate_case(contexts,job_id,*,replica_reserved_bytes=96*GIB,maximum_batch_bytes=64*GIB):
    require(0<len(job_id)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job_id),
        'case_replication_job_identity')
    primary=contexts['primary'];root=primary.checked();published=root/'runs'/job_id
    rows=[(p.relative_to(root).as_posix(),validate_reference(load(p))) for p in sorted(published.rglob('*.archive.json'))]
    require(rows,'case_replication_no_retained_objects')
    objects={ref['sha256']:ref for _,ref in rows};total=sum(ref['bytes'] for ref in objects.values())
    require(0<total<=maximum_batch_bytes,'case_replication_declared_batch_ceiling')
    result=dict(kind='dendr_timelearner2_case_replication',schema_version=1,job_id=job_id,
        unique_objects=len(objects),bytes=total,objects=list(objects.values()),source_storage_id=primary.storage_id,
        all_sources_preserved=True,source_files_deleted=0,transfer_host='10.245.1.14',
        scientific_DATA_readers_executed=0,native_calls=0)
    replica=contexts.get('replica')
    if replica is None:return dict(result,status='deferred_replica_not_configured',all_destinations_verified=False)
    try:
        replica.checked();free=shutil.disk_usage(replica.root).free
    except OSError as error:
        return dict(result,status='deferred_replica_unavailable',reason=repr(error),all_destinations_verified=False)
    if free<64*GIB+replica_reserved_bytes+total:
        return dict(result,status='deferred_replica_space',free_bytes=free,
            required_free_bytes=64*GIB+replica_reserved_bytes+total,all_destinations_verified=False)
    for ref in objects.values():replicate(ref,primary,replica)
    for relative,ref in rows:copy_exact(root/relative,replica.root/relative)
    incoming=root/'incoming'/job_id;controls=[]
    if incoming.exists():
        for path in sorted(incoming.iterdir()):
            require(path.is_file() and not path.is_symlink() and path.stat().st_size<=16*1024**2,
                'case_replication_input_scope_or_size')
            copy_exact(path,replica.root/'incoming'/job_id/path.name);controls.append(path.name)
    result.update(status='verified',target_storage_id=replica.storage_id,
        all_destinations_verified=True,sidecars=[r[0] for r in rows],exact_control_files=controls,
        replica_reserve_bytes_accounted=replica_reserved_bytes)
    raw=(json.dumps(result,indent=2,allow_nan=False)+'\n').encode()
    name='case-'+hashlib.sha256(job_id.encode()).hexdigest()[:12]+'-'+hashlib.sha256(raw).hexdigest()[:12]+'.json'
    for target in (root/'replication'/name,replica.root/'replication'/name):
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():require(target.read_bytes()==raw,'case_replication_existing_receipt_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    return result
