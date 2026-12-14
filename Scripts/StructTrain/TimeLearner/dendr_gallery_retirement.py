"""Retire only exact, twice archived trees of one closed gallery on Linux."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
import time

from .native_evidence import load,require
from .runtime import file_record


def reserve_with_wait(registry, attempt, paths, *, demands, ttl_seconds,
                      maximum_wait_seconds=180, clock=time.monotonic, sleep=time.sleep,
                      heartbeat=lambda: None):
    """Wait for a bounded admission race; never repeat retirement or deletion."""
    from .resource_reservations import ReservationError
    require(0 < maximum_wait_seconds <= 600,'gallery_retirement_admission_wait_bound')
    deadline=clock()+maximum_wait_seconds
    while True:
        try:
            return registry.reserve(attempt,paths,ttl_seconds=ttl_seconds,demands=demands)
        except ReservationError as error:
            if str(error) not in ('reservation_resource_conflict','reservation_capacity_exhausted'):
                raise
            remaining=deadline-clock()
            if remaining<=0:raise
            heartbeat();sleep(min(1.,remaining))


def executor_layout(worker):
    layouts={
        'M40':('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work','/media/user/Data/TimeLearnerRefactor',
            '/media/user/Data/Nmsdk-DendrTimeLearner-2-Data'),
        'Elder':('/home/user/dendr-timelearner2','/home/user/timelearner-refactor',
            '/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data'),
        'Worker4':('/home/user/dendr-timelearner2','/home/user/Nmsdk-experiments',
            '/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data')}
    require(worker in layouts,'gallery_retirement_unknown_executor')
    return tuple(Path(p) for p in layouts[worker])


def verify_tree(path,expected,heartbeat=lambda:None):
    path=Path(path)
    require(path.is_dir() and not path.is_symlink() and path.resolve(strict=True)==path,
        'gallery_retirement_tree_alias')
    files={};allowed_dirs={''}
    for name in expected:
        relative=Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts,'gallery_retirement_member_scope')
        allowed_dirs.update(p.as_posix() for p in relative.parents if p!=Path('.'))
    for p in path.rglob('*'):
        require(not p.is_symlink() and p.resolve(strict=True).is_relative_to(path),'gallery_retirement_member_alias')
        relative=p.relative_to(path).as_posix()
        if p.is_dir():require(relative in allowed_dirs,'gallery_retirement_unknown_directory')
        else:
            require(p.is_file(),'gallery_retirement_special_member');files[relative]=p
    require(set(files)==set(expected),'gallery_retirement_file_inventory')
    total=0
    for name,p in files.items():
        r=file_record(p)
        require(dict(bytes=r['size'],sha256=r['sha256'])==expected[name],'gallery_retirement_bytes_changed')
        total+=r['size'];heartbeat()
    return dict(path=str(path),bytes=total,files=len(files))


def confined(path,source,publication):
    require(path in {source/n for n in ('package','restored','prepared','figures')}|
        {publication/n for n in ('package','verified-restoration')},'gallery_retirement_delete_scope')
    require(path.resolve(strict=True)==path and not path.is_symlink(),'gallery_retirement_final_alias')


def retire(context,replica,base,host,source_job,publication_job,*,dry_run=True,expected_proof=None):
    require(sys.platform=='linux','gallery_retirement_compute_server_required')
    from .resource_reservations import Reservations
    from .external_archive import resolve,store
    from .generated_metadata import write_json_record
    for job in (source_job,publication_job):
        require(type(job) is str and 0<len(job)<=180 and
            all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job),'gallery_retirement_job_identity')
    base=Path(base);host=Path(host)
    require((base,host) in {executor_layout(w)[:2] for w in ('M40','Elder','Worker4')} and
        source_job!=publication_job,'gallery_retirement_executor_layout')
    root=context.checked();replica.checked()
    require(context.study_id==replica.study_id=='dendr-timelearner2' and
        context.archive_id==replica.archive_id and context.storage_id!=replica.storage_id and
        context.role=='primary' and replica.role=='replica','gallery_retirement_two_distinct_copies_required')
    source=base/'readbacks'/source_job;publication=base/'readbacks'/publication_job
    for p in (source,publication):require(p.resolve(strict=True)==p and p.is_dir(),'gallery_retirement_readback_alias')
    q=load(base/'controls'/source_job/'request.json')
    require(q['job_id']==source_job and q['unit']=='dendr-timelearner2-'+source_job,'gallery_retirement_request_identity')
    require(executor_layout(q.get('worker_host','Elder'))[:2]==(base,host),
        'gallery_retirement_source_executor_mismatch')
    p=subprocess.run(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState'],
        capture_output=True,text=True,check=True)
    state=dict(row.split('=',1) for row in p.stdout.splitlines() if '=' in row)
    require(state.get('MainPID')=='0' and state.get('ActiveState')=='inactive','gallery_retirement_producer_live')
    main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None;published=root/'runs'/publication_job
    try:
        attempt='dtl2-gallery-retire-'+uuid.uuid4().hex
        lease=reserve_with_wait(main,attempt,[dict(path=str(source),access='write'),dict(path=str(publication),access='write'),
            dict(path=str(base/'controls'/source_job),access='read')],
            ttl_seconds=3600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
        disk=reserve_with_wait(volume,attempt,[dict(path=str(root/'objects'),access='write'),dict(path=str(published),access='write')],
            ttl_seconds=3600,demands=dict(disk_bytes=64*1024**2),
            heartbeat=lambda:main.heartbeat(lease['token'],ttl_seconds=3600))
        def beat():
            main.heartbeat(lease['token'],ttl_seconds=3600);volume.heartbeat(disk['token'],ttl_seconds=3600)
        refs=[]
        def twice(ref):
            resolve(ref,context);resolve(ref,replica);refs.append(ref);beat();return ref
        def retained(name):
            sidecar=published/(name+'.archive.json')
            require(sidecar.read_bytes()==(replica.root/sidecar.relative_to(root)).read_bytes(),
                'gallery_retirement_replica_sidecar_changed')
            return load(resolve(twice(load(sidecar)),context))
        result=retained('publication.json');producer=retained('producer-terminal.json')
        require(result['execution']=='completed' and result['validity']=='valid' and result['source_job']==source_job and
            result['native_model_calls']==0 and result['manifest_files_and_batch_sources_verified'] and
            producer==load(source/'terminal.json'),'gallery_retirement_not_complete')
        require(result==load(publication/'result.json'),'gallery_retirement_local_publication_changed')
        gallery_refs=result['references']
        for ref in gallery_refs.values():twice(ref)
        original_terminal=twice(q['source_terminal'] if q['schema_version']==2 else q['Cal_terminal'])
        original=load(resolve(original_terminal,context));original_refs=original['publication']['references']
        for ref in original_refs.values():twice(ref)
        gallery_index=load(resolve(gallery_refs['bundle/bundle.json'],context))['members']
        original_index=load(resolve(original_refs['bundle/bundle.json'],context))['members']
        request_record=file_record(base/'controls'/source_job/'request.json')
        require(gallery_index['controls/request.json']==dict(bytes=request_record['size'],sha256=request_record['sha256']),
            'gallery_retirement_request_not_bound_to_publication')
        def pack(refs):return {name:dict(bytes=r['bytes'],sha256=r['sha256']) for name,r in refs.items()}
        def prefix(name):return {n[len(name):]:r for n,r in gallery_index.items() if n.startswith(name)}
        trees=[(source/'package',pack(original_refs)),(source/'restored',original_index),
            (source/'prepared',prefix('preparation/')),(source/'figures',prefix('figures/')),
            (publication/'package',pack(gallery_refs)),(publication/'verified-restoration',gallery_index)]
        proof=publication/'retirement.json';before=publication/'retirement-before.json'
        if proof.exists():
            prior=load(proof)
            require(prior['source_job']==source_job and prior['publication_job']==publication_job,
                'gallery_retirement_existing_proof_identity')
            require(all(not path.exists() and not path.is_symlink() for path,_ in trees),
                'gallery_retirement_recreated_derivative')
            ref=store(proof,context);sidecar=published/'retirement.json.archive.json'
            if sidecar.exists():require(load(sidecar)==ref,'gallery_retirement_existing_proof_reference_changed')
            else:write_json_record(sidecar,ref,output_root=published)
            return dict(state='already_retired',proof=prior,reference=ref)
        prior=load(before) if before.exists() else None;rows=[]
        for path,expected in trees:
            require(expected,'gallery_retirement_empty_expected_tree')
            if not path.exists() and prior is not None:
                row=next(r for r in prior['derivatives'] if r['path']==str(path));rows.append(row);continue
            confined(path,source,publication);rows.append(verify_tree(path,expected,beat))
        record=dict(kind='dendr_timelearner2_gallery_derivative_retirement',schema_version=1,
            source_job=source_job,publication_job=publication_job,derivatives=rows,
            retired_bytes=sum(r['bytes'] for r in rows),original_objects_verified_on_both_storages=refs,
            original_objects_deleted=0,local_controls_and_compact_results_preserved=True,native_model_calls=0)
        if prior is not None:require(prior==record,'gallery_retirement_interrupted_scope_changed')
        if dry_run:return dict(state='verified_no_deletion',proof=record,files_deleted=0)
        require(expected_proof==record,'gallery_retirement_saved_dry_run_required')
        if not before.exists():write_json_record(before,record,output_root=publication)
        for path,_ in trees:
            if path.exists():confined(path,source,publication);shutil.rmtree(path)
        write_json_record(proof,record,output_root=publication)
        ref=store(proof,context);write_json_record(published/'retirement.json.archive.json',ref,output_root=published)
        return dict(state='derivatives_retired',proof=record,reference=ref)
    finally:
        if disk:volume.release(disk['token'],note='Only two-copy verified gallery derivatives retired; archives preserved')
        if lease:main.release(lease['token'],note='Closed gallery derivative verification and retirement finished')
