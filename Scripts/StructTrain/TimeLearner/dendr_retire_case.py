"""Retire only byte-verified, twice archived derivatives of one closed case.

No scientific decoder, no model call. Native control/binding files and compact
results remain locally available; original lossless objects remain on both
independent storages. Unknown or changed files prohibit deletion.
"""
import json
from pathlib import Path
import shutil
import uuid


def replica_root_for_host(host_root):
    """Use each admitted executor's own Data4 mount; never invent an alias."""
    roots={
        Path('/home/user/timelearner-refactor'):Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data'),
        Path('/media/user/Data/TimeLearnerRefactor'):Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Data'),
        Path('/home/user/Nmsdk-experiments'):Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data')}
    try:return roots[Path(host_root)]
    except KeyError:raise ValueError('retire_unknown_executor_layout') from None


def retire_closed(payload,q,output,end,primary_context,host_root,sdk):
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    gib=1024**3;primary=primary_context.checked();job=q['job_id'];proof=output/'retirement.json'
    if proof.exists():return dict(state='derivatives_retired',proof=load(proof))
    require(output.resolve(strict=True)==output and output.name==job,'retire_output_alias_or_identity')
    replica=ArchiveContext(replica_root_for_host(host_root),'dendr-timelearner2',
        primary_context.archive_id,payload['replica_storage_id'],'replica');replica.checked()
    require(replica.storage_id!=primary_context.storage_id,'retire_requires_distinct_replica')
    published=primary/'runs'/job
    science_ref=load(published/'scientific-result.json.archive.json');science=load(resolve(science_ref,primary_context))
    required=['terminal.json','scientific-result.json']
    if 'source_snapshot' in science or 'selected_frozen_model' in science:required.append('physical-model.json')
    for logical in required:
        ref=load(published/(logical+'.archive.json'));resolve(ref,primary_context);resolve(ref,replica)
    main=Reservations.open_existing(host_root/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host_root/'resource-reservations-disk2tb.sqlite3')
    m=Reservations.read_snapshot(host_root/'resource-reservations.sqlite3')['available']
    v=Reservations.read_snapshot(host_root/'resource-reservations-disk2tb.sqlite3')['available']
    if m['slots']<1 or m['memory_bytes']<gib or m['disk_bytes']<64*1024**2 or v['disk_bytes']<64*1024**2:
        return dict(state='deferred_resources',operation='retire_closed_derivatives')
    lease=disk=None
    try:
        shared=primary/'historical-input-cache'/job
        attempt='dtl2-retire-'+job+'-'+uuid.uuid4().hex[:12]
        lease=main.reserve(attempt,[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')],
            ttl_seconds=3600,demands=dict(slots=1,memory_bytes=gib,disk_bytes=64*1024**2))
        disk=volume.reserve(attempt,[dict(path=str(p),access='write') for p in
            (primary/'objects',published,shared,shared.with_name(shared.name+'-package'))],
            ttl_seconds=3600,demands=dict(disk_bytes=64*1024**2))
        references=end['publication']['references']
        for ref in references.values():resolve(ref,primary_context);resolve(ref,replica)
        index=load(resolve(references['bundle/bundle.json'],primary_context));members=index['members']
        candidates=[];work=output/'source'
        def verify_tree(path,expected):
            require(path.resolve(strict=True)==path and not path.is_symlink(),'retire_derivative_alias')
            actual={p.relative_to(path).as_posix():p for p in path.rglob('*') if p.is_file() or p.is_symlink()}
            require(set(actual)==set(expected),'retire_unknown_or_missing_derivative_files:'+str(path))
            size=0
            for name,p in actual.items():
                require(not p.is_symlink() and p.resolve(strict=True).is_relative_to(path),'retire_derivative_file_alias')
                r=file_record(p);require(dict(bytes=r['size'],sha256=r['sha256'])==expected[name],
                    'retire_derivative_bytes_changed:'+str(p));size+=r['size']
                main.heartbeat(lease['token'],ttl_seconds=3600);volume.heartbeat(disk['token'],ttl_seconds=3600)
            candidates.append(dict(path=str(path),bytes=size,files=len(actual)))
        for path in sorted((work/'cases').glob('*/native')):
            if not path.is_dir():continue
            prefix='controller/'+path.relative_to(work).as_posix()+'/'
            verify_tree(path,{name[len(prefix):]:r for name,r in members.items() if name.startswith(prefix)})
        pack_expected={logical:dict(bytes=ref['bytes'],sha256=ref['sha256']) for logical,ref in references.items()}
        for path in (output/'package',output/'verified-restoration-package',output/'primary-verified-cache-package',
            shared.with_name(shared.name+'-package')):
            if path.exists():verify_tree(path,pack_expected)
        for path in (output/'verified-restoration',output/'primary-verified-cache',shared):
            if path.exists():verify_tree(path,members)
        # All trees and both source copies have been checked before the first
        # removal. The allow-list contains only this case's generated trees.
        for row in candidates:
            path=Path(row['path']);allowed=path.is_relative_to(output) or path in (shared,shared.with_name(shared.name+'-package'))
            require(allowed and path.resolve(strict=True)==path,'retire_final_path_confinement')
        record=dict(kind='dendr_timelearner2_verified_derivative_retirement',schema_version=1,job_id=job,
            original_publication=references,primary_storage_id=primary_context.storage_id,
            replica_storage_id=replica.storage_id,all_original_objects_verified_on_both_storages=True,
            derivatives=candidates,retired_bytes=sum(r['bytes'] for r in candidates),
            preserved_local_native_controls=True,scientific_operations_repeated=0,original_objects_deleted=0)
        if payload.get('retirement_dry_run',False):
            return dict(state='verified_derivatives_ready',proof=record,files_deleted=0)
        # Save the authorization/evidence before deleting. If interrupted, the
        # exact intended trees remain reviewable and no model is restarted.
        write_json_record(output/'retirement-before.json',record,output_root=output)
        for row in candidates:shutil.rmtree(Path(row['path']))
        write_json_record(proof,record,output_root=output)
        ref=store(proof,primary_context)
        write_json_record(published/'retirement.json.archive.json',ref,output_root=published)
        return dict(state='derivatives_retired',proof=record,reference=ref)
    finally:
        if disk:volume.release(disk['token'],note='Only two-copy verified derivatives of this closed case retired')
        if lease:main.release(lease['token'],note='Native controls, compact results and all original archives preserved')
