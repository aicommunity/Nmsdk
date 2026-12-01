"""One claimed P8 case, genuine native closure and a separately owned reader."""
from __future__ import annotations
import argparse
from contextlib import contextmanager,redirect_stdout
from datetime import datetime,timezone
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import arbor_transfer_runtime as t
from main_capacity import DiskCapacity,record
from main_evaluation_claim import acquire
from windows_owned_worker import OwnedWorker

h=t.h

def tree_bytes(paths):
    total=0;seen=set()
    for path in paths:
        path=Path(path).absolute()
        if not path.exists():continue
        for item in ([path] if path.is_file() else [path,*path.rglob('*')]):
            h.need(not item.is_symlink() and not item.is_junction(),'arbor_dispatch_metadata_reparse_point')
            absolute=item.resolve(strict=True)
            if absolute in seen:continue
            seen.add(absolute)
            if item.is_file():total+=item.stat().st_size
    return total

@contextmanager
def exclusive_dispatch(path):
    import msvcrt
    stream=Path(path).open('a+b')
    try:
        stream.seek(0)
        if not stream.read(1):stream.write(b'\0');stream.flush()
        stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
    finally:stream.close()

def supervise_reader(*,python,entry,arguments,output,metadata_paths,policy,minimum_free_bytes):
    stop=None;peak=0
    with OwnedWorker(python=python,entry=entry,arguments=arguments,output=output,
        memory_bytes=policy['analysis_job_memory_bytes'],maximum_processes=policy['analysis_job_maximum_processes'],
        maximum_wall_seconds=policy['analysis_job_wall_seconds']) as worker:
        while True:
            used=tree_bytes(metadata_paths);peak=max(peak,used)
            if used>=policy['metadata_retention_reservation_bytes']-policy['metadata_stop_margin_bytes']:
                stop='metadata_retention_threshold'
            if shutil.disk_usage(output).free<minimum_free_bytes:stop=stop or 'minimum_free_disk_bytes'
            result=worker.cancel() if stop else worker.poll()
            if result is not None:break
            time.sleep(.1)
    # Include files written immediately before the final process signal.
    final_bytes=tree_bytes(metadata_paths);peak=max(peak,final_bytes)
    if final_bytes>=policy['metadata_retention_reservation_bytes']-policy['metadata_stop_margin_bytes']:
        stop=stop or 'metadata_retention_threshold'
    if shutil.disk_usage(output).free<minimum_free_bytes:stop=stop or 'minimum_free_disk_bytes'
    return {'worker':result,'stop_reason':stop,'peak_metadata_bytes':peak,
        'final_metadata_bytes':final_bytes,'final_guard_after_job_closure':True,
        'metadata_stop_is_atomic_ceiling':False,'models_started_by_this_reader_wrapper':False}

def context(a):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'arbor_dispatch_server_and_source')
    source=a.source_root.resolve(strict=True)
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    env['PATH']=str(Path(t.GIT).parent)+os.pathsep+env.get('PATH','')
    os.environ.update({k:env[k] for k in ('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0','GIT_CONFIG_VALUE_0',
        'GIT_CONFIG_KEY_1','GIT_CONFIG_VALUE_1','PATH')})
    head=subprocess.check_output([t.GIT,'-C',str(source),'rev-parse','HEAD'],env=env).decode().strip()
    h.need(head==a.root_commit and not subprocess.check_output([t.GIT,'-C',str(source),'status','--porcelain','--untracked-files=all'],env=env).strip(),
        'arbor_dispatch_frozen_source_revision')
    index=h.read(source/(t.RUNTIME+'conditions.json'))
    h.need(index['runtime_execution_allowed'] is True and index['protocol_id']==t.PROTOCOL and
        set(index['configurations'])==set(index['bound_condition_ids'])==set(t.design.ids()) and a.condition_id in index['configurations'],
        'arbor_dispatch_complete_bound_index_required')
    config_record=index['configurations'][a.condition_id]
    h.need(t.design.source_record(source,config_record['workspace_path'])==config_record,'arbor_dispatch_configuration_changed')
    config=h.read(source/config_record['workspace_path']);t.runtime_configuration(source,config)
    seal=h.load('arbor_dispatch_archive',source/(t.SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data,'arbor_dispatch_data_root')
    actual=t.recheck(source,source,a.root_commit,data,config,seal)
    protocol=h.read(source/(t.BASE+'protocols/'+t.PROTOCOL+'.json'))
    h.need(protocol['kind']=='axone_trained_arbor_transfer_contract' and protocol['runtime_execution_allowed'] is True and
        protocol['one_guarded_condition_per_process_required'] is True and protocol['full_matrix_execution_allowed'] is False and
        protocol['maximum_windows_per_condition']==3 and set(protocol['bound_condition_ids'])==set(t.design.ids()) and
        config_record in protocol['source_records'] and t.TEST_PREFIX+a.condition_id in protocol['expected_test_ids'],
        'arbor_dispatch_protocol_scope')
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
        pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True)==data,'arbor_dispatch_quantity_pool_changed')
    return SimpleNamespace(source=source,index=index,config_record=config_record,config=config,data=data,seal=seal,pool=pool,env=env,actual=actual)

def meta_paths(ctx,attempt_id):
    paths=[ctx.data/'Experiments'/('dispatch-'+attempt_id),ctx.data/'Reservations/MainDisk'/(attempt_id+'-metadata.json'),
        ctx.data/'Reservations/MainDisk'/(attempt_id+'.json'),ctx.data/'Seals'/attempt_id]
    paths+=list((ctx.data/'Experiments').glob(attempt_id+'-analysis-*'))
    paths+=list((ctx.data/'Experiments').glob('dispatch-'+attempt_id+'-audit-*'))
    paths+=list((ctx.data/'Seals').glob(attempt_id+'-analysis-*'))
    paths+=list((ctx.data/'Seals').glob('dispatch-'+attempt_id+'*'))
    return paths

def run_analysis(ctx,a,attempt_id,pointer_path,control,state,analysis_number):
    h.need(re.fullmatch('[0-9]{2}',analysis_number) is not None,'arbor_dispatch_analysis_number')
    native=h.verified_pointer(ctx.data,pointer_path,ctx.seal,True)
    gate=h.member(ctx.data,native['attempt_relative']);verdict=h.read(gate/'result.json')
    h.need(verdict['selected_test_id']==t.TEST_PREFIX+a.condition_id and
        h.read(gate/'runtime.json')['source_closure']['root']['head']==a.root_commit,'arbor_dispatch_analysis_parent_or_revision')
    state['native_process_closure_verified']=True
    metadata_ticket=ctx.data/'Reservations/MainDisk'/(attempt_id+'-metadata.json')
    ctx.pool.admit(metadata_ticket,case_id=a.condition_id+'_metadata',root_commit=a.root_commit,storage_id=h.ARCHIVE,
        minimum_bytes=ctx.config['dispatch_limits']['metadata_retention_reservation_bytes'])
    analysis_id=attempt_id+'-analysis-'+analysis_number;analysis=ctx.data/'Experiments'/analysis_id
    h.need(not analysis.exists() and not (ctx.data/'Seals'/analysis_id).exists(),'arbor_dispatch_fresh_analysis_required')
    paths=meta_paths(ctx,attempt_id)+[control,analysis]
    policy=ctx.config['dispatch_limits']
    h.need(tree_bytes(paths)<policy['metadata_retention_reservation_bytes']-16*1024**2,'arbor_dispatch_analysis_metadata_headroom')
    entry=ctx.source/(t.SCRIPTS+'arbor_transfer_audit.py');adapter=ctx.source/(t.SCRIPTS+'Seal-Server15Attempt.py')
    arguments=['--data-root',str(ctx.data),'--native-pointer',str(pointer_path),'--archive-adapter',str(adapter),
        '--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(analysis)]
    (control/'analysis-request.json').write_bytes(t.design.encoded({'arguments':arguments,'policy':policy}))
    state['analysis_controller_started']=True;write_state(control,state)
    owned=supervise_reader(python=sys.executable,entry=entry,arguments=arguments,output=control/'analysis-job',
        metadata_paths=paths,policy=policy,minimum_free_bytes=ctx.config['execution_limits']['minimum_free_bytes'])
    (control/'analysis-worker.json').write_bytes(t.design.encoded(owned));state['analysis_worker_closed']=owned['worker']['all_processes_closed']
    if (analysis/'result.json').exists():
        with redirect_stdout(io.StringIO()):
            ctx.seal.seal(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=analysis_id,
                maximum_bytes=policy['metadata_retention_reservation_bytes'],maximum_files=10000))
            ctx.seal.verify(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,verify_pointer=ctx.data/'Seals'/analysis_id/'pointer.archive.json',
                maximum_bytes=policy['metadata_retention_reservation_bytes'],maximum_files=10000))
        state['analysis_pointer']={'path':str(ctx.data/'Seals'/analysis_id/'pointer.archive.json'),**record(ctx.data/'Seals'/analysis_id/'pointer.archive.json')}
    h.need(owned['worker']['all_processes_closed'] is True and owned['worker']['validity']=='valid' and
        owned['worker']['execution']=='completed' and owned['worker']['returncode']==0 and owned['stop_reason'] is None,
        'arbor_dispatch_independent_reader_failed_without_native_replay')
    checked=h.read(analysis/'result.json')
    h.need(checked['analysis_complete'] is True and checked['condition_id']==a.condition_id and checked['windows']==3 and checked['samples']==90003,
        'arbor_dispatch_independent_analysis_scope')
    state.update(independent_transfer_analysis_complete=True,analysis_complete=True,complete=True,status='transfer_and_independent_analysis_complete')

def write_state(control,state):
    (control/'result.json').write_bytes(t.design.encoded(state))

def execute(a):
    ctx=context(a);config=ctx.config;limits=config['execution_limits'];policy=config['dispatch_limits']
    ordinal=sorted(ctx.index['configurations']).index(a.condition_id);attempt_id=f'atx-{a.root_commit[:8]}-{ordinal:03d}-01'
    attempt=ctx.data/'NativeChecks'/attempt_id
    if a.analysis_only:
        pointer_path=a.native_pointer.resolve(strict=True)
        h.need(pointer_path==ctx.data/'Seals'/attempt_id/'pointer.archive.json','arbor_dispatch_analysis_only_native_identity')
        control=ctx.data/'Experiments'/('dispatch-'+attempt_id+'-audit-'+a.analysis_number)
    else:
        h.need(a.native_pointer is None and a.analysis_number=='01','arbor_dispatch_native_cannot_select_analysis_replay')
        control=ctx.data/'Experiments'/('dispatch-'+attempt_id)
        h.need(not attempt.exists() and not (ctx.data/'Seals'/attempt_id).exists(),'arbor_dispatch_no_native_retry')
    h.need(not control.exists(),'arbor_dispatch_fresh_control_required')
    state={'kind':'axone_trained_arbor_transfer_dispatch','schema_version':1,'condition_id':a.condition_id,'span_ms':config['span_ms'],
        'root_commit':a.root_commit,'attempt_id':attempt_id,'analysis_only':a.analysis_only,'native_controller_started':False,
        'native_process_closure_verified':False,'analysis_controller_started':False,'analysis_worker_closed':False,
        'independent_transfer_analysis_complete':False,'analysis_complete':False,'complete':False,'finished':False,
        'metadata_retention_reservation_automatically_released':False,'scientific_matrix_complete':False}
    if not a.analysis_only:
        h.need(shutil.disk_usage(ctx.data).free>=limits['minimum_free_bytes']+limits['maximum_primary_bytes']+t.GIB+
            policy['metadata_retention_reservation_bytes'],'arbor_dispatch_free_disk')
        with ctx.pool.transaction() as db:
            quantity=ctx.pool.quantities(db)
        h.need(quantity['reserved_bytes']+quantity['committed_bytes']+limits['maximum_primary_bytes']+t.GIB+
            policy['metadata_retention_reservation_bytes']<=quantity['capacity_bytes'],'arbor_dispatch_preflight_quantity_capacity')
        t.CLAIMS.mkdir(exist_ok=True)
        binding={'case_id':a.condition_id,'native_pointer':config['training_binding']['native_pointer'],'archive':config['training_binding']['archive']}
        claim=acquire(t.CLAIMS,a.condition_id,binding,a.root_commit,attempt_id,protocol_id=t.PROTOCOL)
        state['primary_claim']={'path':str(claim),**record(claim)}
    control.mkdir(parents=True);write_state(control,state)
    try:
        if not a.analysis_only:
            metadata_ticket=ctx.pool.reserve(attempt_id+'-metadata',a.condition_id+'_metadata',a.root_commit,
                policy['metadata_retention_reservation_bytes'],str(uuid.uuid4()))
            state['metadata_retention_reservation']={'path':str(metadata_ticket),**record(metadata_ticket)}
            ticket_path=ctx.pool.reserve(attempt_id,a.condition_id,a.root_commit,limits['maximum_primary_bytes']+t.GIB,str(uuid.uuid4()))
            state['native_disk_reservation']={'path':str(ticket_path),**record(ticket_path)}
            args=[sys.executable,'-I','-S','-B',str(ctx.source/(t.SCRIPTS+'Run-Server15NativeGate.py')),
                '--source-root',str(ctx.source),'--runtime',str(a.runtime.resolve(strict=True)),'--cache',str(a.cache.resolve(strict=True)),
                '--protocol',str(ctx.source/(t.BASE+'protocols/'+t.PROTOCOL+'.json')),'--data-root',str(ctx.data),'--output',str(attempt),
                '--archive-id',h.ARCHIVE,'--expected-root-commit',a.root_commit,'--partition','all','--case-id',t.TEST_PREFIX+a.condition_id,
                '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
                '--main-condition',str(ctx.source/ctx.config_record['workspace_path']),'--capacity-reservation',str(ticket_path)]
            (control/'request.json').write_bytes(t.design.encoded({'arguments':args,'limits':limits}));state['native_controller_started']=True;write_state(control,state)
            with (control/'supervisor.stdout.log').open('xb') as stdout,(control/'supervisor.stderr.log').open('xb') as stderr:
                child=subprocess.run(args,stdout=stdout,stderr=stderr,env=ctx.env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            state['supervisor_returncode']=child.returncode
            h.need((attempt/'result.json').exists(),'arbor_dispatch_native_terminal_missing_reservation_retained')
            with redirect_stdout(io.StringIO()):
                ctx.seal.seal(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,attempt=attempt,role='native',seal_id=attempt_id,maximum_bytes=64*t.GIB,maximum_files=1000000))
                pointer_path=ctx.data/'Seals'/attempt_id/'pointer.archive.json'
                ctx.seal.verify(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,verify_pointer=pointer_path,maximum_bytes=64*t.GIB,maximum_files=1000000))
            pointer=h.read(pointer_path);ticket=h.read(ticket_path)
            state['quantity_commit']=ctx.pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            state.update(native_process_closure_verified=True,native_pointer={'path':str(pointer_path),**record(pointer_path)},
                native_checks_passed=pointer['status']['native_checks_passed'])
            h.need(child.returncode==0 and state['native_checks_passed'] is True,'arbor_dispatch_closed_native_failure')
        else:state.update(native_pointer={'path':str(pointer_path),**record(pointer_path)})
        run_analysis(ctx,a,attempt_id,pointer_path,control,state,a.analysis_number)
    except Exception:state.update(status='stopped_without_native_retry',failure=traceback.format_exc())
    state['finished']=True;state['finished_utc']=datetime.now(timezone.utc).isoformat();state['metadata_observed_bytes']=tree_bytes(meta_paths(ctx,attempt_id))
    write_state(control,state)
    with redirect_stdout(io.StringIO()):
        ctx.seal.seal(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,attempt=control,role='analysis',seal_id=control.name,maximum_bytes=128*1024**2,maximum_files=10000))
        ctx.seal.verify(SimpleNamespace(data_root=ctx.data,archive_id=h.ARCHIVE,verify_pointer=ctx.data/'Seals'/control.name/'pointer.archive.json',maximum_bytes=128*1024**2,maximum_files=10000))
    return state

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('runtime','cache','native-pointer'):p.add_argument('--'+name,type=Path)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--analysis-only',action='store_true');p.add_argument('--analysis-number',default='01')
    a=p.parse_args();h.need(re.fullmatch('[0-9]{2}',a.analysis_number),'arbor_dispatch_analysis_number')
    h.need((a.analysis_only and a.native_pointer is not None) or (not a.analysis_only and a.runtime is not None and a.cache is not None),
        'arbor_dispatch_required_execution_arguments')
    if not a.analysis_only:
        a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
        h.need(a.runtime.is_dir() and a.cache.is_file(),'arbor_dispatch_runtime_and_cache_paths')
    with exclusive_dispatch(Path(r'C:\Projects\nmsdk-axone-control\local-evaluation-admission-worker.lock')):
        h.need(not (a.data_root/'Locks/native-worker.lock.group-active.json').exists(),'arbor_dispatch_unresolved_native_group')
        state=execute(a)
    print(json.dumps({k:state.get(k) for k in ('condition_id','status','complete','failure')}));return 0 if state['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
