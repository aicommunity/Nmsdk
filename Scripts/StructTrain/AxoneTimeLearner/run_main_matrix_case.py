"""One permanent P4 claim, genuine native execution and owned independent audit."""
from __future__ import annotations
import argparse
from contextlib import contextmanager,redirect_stdout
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

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_canonical_phase as phase
import main_training_claim as claims
import main_analysis_storage as cache_storage
from main_capacity import DiskCapacity,record
from main_execution_budget import GIB,validate_limits
from windows_owned_worker import OwnedWorker

h=phase.h;CONTROL=Path(r'C:\Projects\nmsdk-axone-control');CLAIMS=CONTROL/'main-training-primary-claims-v1'
META_BYTES=128*1024**2;ANALYSIS_BYTES=64*GIB;STOP_MARGIN=4*1024**2

def tree_bytes(paths):
    total=0;seen=set()
    for path in paths:
        path=Path(path).absolute()
        if not path.exists():continue
        for item in ([path] if path.is_file() else [path,*path.rglob('*')]):
            h.need(not item.is_symlink() and not item.is_junction(),'main_pipeline_output_reparse')
            absolute=item.resolve(strict=True)
            if absolute in seen:continue
            seen.add(absolute)
            if item.is_file():total+=item.stat().st_size
    return total

@contextmanager
def exclusive_dispatch(path):
    import msvcrt
    with Path(path).open('a+b') as stream:
        stream.seek(0)
        if not stream.read(1):stream.write(b'\0');stream.flush()
        stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)

def context(a):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'main_pipeline_server_and_revision')
    source=a.source_root.resolve(strict=True);env=dict(os.environ)
    env.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    env['PATH']=str(Path(git).parent)+os.pathsep+env.get('PATH','');os.environ.update({k:env[k] for k in ('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0',
        'GIT_CONFIG_VALUE_0','GIT_CONFIG_KEY_1','GIT_CONFIG_VALUE_1','PATH')})
    h.need(subprocess.check_output([git,'-C',str(source),'rev-parse','HEAD'],env=env).decode().strip()==a.root_commit and
        not subprocess.check_output([git,'-C',str(source),'status','--porcelain','--untracked-files=all'],env=env).strip(),'main_pipeline_exact_clean_sdk')
    index=phase.checked_index(source);h.need(a.condition_id in index['configurations'],'main_pipeline_known_condition')
    config,condition=phase.checked_configuration(source,index,a.condition_id)
    seal=h.load('main_pipeline_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data,'main_pipeline_data_root')
    validate_limits(config['execution_limits']);admitted=phase.require_phase(source,a.root_commit,data,a.condition_id,a.canonical_phase_pointer,seal)
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
        pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'],'main_pipeline_quantity_registry')
    attempt=f'am-{a.root_commit[:8]}-{list(index["configurations"]).index(a.condition_id):03d}-01'
    recovery=None
    if getattr(a,'prestart_recovery_plan',None) is not None or getattr(a,'prestart_recovery_bin_commit',None) is not None:
        import prestart_training_recovery as prestart
        attempt,recovery=prestart.select_attempt(a,data=data,source=source,config=config,condition=condition,seal=seal,normal_attempt=attempt)
    return SimpleNamespace(source=source,index=index,config=config,condition=condition,seal=seal,data=data,pool=pool,env=env,
        phase=admitted,attempt=attempt,prestart_recovery=recovery,runtime=a.runtime.resolve(strict=True),cache=a.cache.resolve(strict=True))

def reader_guard(analysis_bytes,metadata_bytes,free_bytes,minimum_free):
    if analysis_bytes>=ANALYSIS_BYTES-STOP_MARGIN:return 'analysis_output_threshold'
    if metadata_bytes>=META_BYTES-STOP_MARGIN:return 'metadata_output_threshold'
    if free_bytes<minimum_free:return 'minimum_free_disk_bytes'
    return None


def dispatch_lock(attempt,read_only):
    h.need(type(read_only) is bool and re.fullmatch('[a-z0-9-]+',attempt),'main_pipeline_dispatch_lock_identity')
    return CONTROL/('main-training-reader-'+attempt+'.lock' if read_only else 'local-evaluation-admission-worker.lock')

def verified_native(c,path,root_commit,condition_id):
    native=h.native_case(c.data,path,c.seal,'training',condition_id)
    h.need(h.read(native['gate']/'runtime.json')['source_closure']['root']['head']==root_commit and
        h.read(native['gate']/'main-condition.json')==c.config,'main_pipeline_native_source_or_configuration_changed')
    return native

def reader_mode(a):
    number=a.analysis_number
    preexecuted=getattr(a,'native_preexecuted',False)
    h.need(type(preexecuted) is bool,'main_pipeline_preexecuted_boolean')
    h.need(not preexecuted or (not a.analysis_only and number==1 and getattr(a,'native_group_pointer',None) is not None),
        'main_pipeline_first_group_reader_mode')
    h.need(preexecuted or getattr(a,'native_group_pointer',None) is None,'main_pipeline_unused_group_pointer')
    h.need(type(number) is int and 1<=number<=99 and ((a.analysis_only and number>=2) or (not a.analysis_only and number==1)),
        'main_pipeline_analysis_attempt_number')
    return preexecuted


def run(a):
    c=context(a);number=a.analysis_number;preexecuted=reader_mode(a)
    producer=Path(__file__).resolve();declared=c.source/(h.SCRIPTS+'run_main_matrix_case.py')
    auxiliary_root=getattr(a,'auxiliary_producer_root',None);auxiliary=None
    if producer.read_bytes().replace(b'\r\n',b'\n')!=declared.read_bytes().replace(b'\r\n',b'\n'):
        h.need(re.fullmatch('[0-9a-f]{40}',auxiliary_root or ''),'main_pipeline_auxiliary_commit_required')
        git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
        published=subprocess.check_output([git,'-C',str(CONTROL.parent/'nmsdk-axone-timelearner'),'show',
            auxiliary_root+':'+h.SCRIPTS+'run_main_matrix_case.py'],env=c.env,creationflags=0x08000000)
        h.need(producer.read_bytes().replace(b'\r\n',b'\n')==published,'main_pipeline_auxiliary_not_published')
        auxiliary=dict(root_commit=auxiliary_root,workspace_path=h.SCRIPTS+'run_main_matrix_case.py',
            **record(producer),compiled_sdk_modified=False,reader_executes_models=False)
    analysis_id=c.attempt+f'-analysis-{number:02d}';analysis=c.data/'Experiments'/analysis_id
    control=c.data/'Experiments'/('pipeline-'+c.attempt+('' if not a.analysis_only else f'-audit-{number:02d}'))
    native_path=c.data/'Seals'/c.attempt/'pointer.archive.json';scratch=c.data/'Cache/MainTrainingProjection'/analysis_id
    h.need(not analysis.exists() and not control.exists() and not scratch.exists() and not (c.data/'Seals'/analysis_id).exists(),
        'main_pipeline_fresh_analysis_and_control_required')
    read_only=a.analysis_only or preexecuted
    with exclusive_dispatch(dispatch_lock(c.attempt,read_only)):
        h.need(read_only or not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'main_pipeline_unresolved_native_group')
        minimum=c.config['execution_limits']['minimum_free_bytes'];native_reserve=0 if (a.analysis_only or preexecuted) else c.config['execution_limits']['maximum_primary_bytes']+GIB
        required=native_reserve+ANALYSIS_BYTES+META_BYTES
        h.need(shutil.disk_usage(c.data).free>=minimum+required,'main_pipeline_free_disk_preflight')
        with c.pool.transaction() as db:q=c.pool.quantities(db)
        h.need(q['capacity_bytes']-q['committed_bytes']-q['reserved_bytes']>=required,'main_pipeline_quantity_preflight')
        CLAIMS.mkdir(exist_ok=True)
        reference=c.config['receiver_reference']['archive_sha256']
        group_admission=None
        if a.analysis_only or preexecuted:
            claim=claims.existing(CLAIMS,c.condition,reference,
                c.prestart_recovery['original_attempt_id'] if c.prestart_recovery else c.attempt)
            verified_native(c,native_path,a.root_commit,a.condition_id)
            if preexecuted:
                from Scripts.StructTrain.AxoneTimeLearner.main_native_group_state import verify
                group_admission=verify(c.data,a.native_group_pointer,c.seal,a.root_commit,c.source,a.condition_id)
        else:
            h.need(c.prestart_recovery is None,'main_pipeline_prestart_recovery_requires_preexecuted_group')
            h.need(not native_path.exists() and not (c.data/'NativeChecks'/c.attempt).exists() and
                not (c.data/'Experiments'/('dispatch-'+c.attempt)).exists(),'main_pipeline_native_attempt_already_exists')
            claim=claims.acquire(CLAIMS,c.condition,reference,a.root_commit,c.attempt)
        control.mkdir();state={'kind':'axone_main_case_pipeline','schema_version':1,'condition_id':a.condition_id,
            'root_commit':a.root_commit,'attempt_id':c.attempt,'analysis_id':analysis_id,'analysis_only':a.analysis_only,
            'native_preexecuted':preexecuted,'group_admission':group_admission,
            'analysis_complete':False,'native_controller_started':False,'new_model_executed_by_reader':False,
            'claim_record':{'path':str(claim),**record(claim)},'metadata_reservation_automatically_released':False,
            'scientific_matrix_complete':False,'finished':False}
        if c.prestart_recovery:state['prestart_recovery']=c.prestart_recovery
        if auxiliary is not None:state['auxiliary_pipeline_producer']=auxiliary
        def save():
            (control/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        try:
            meta=c.pool.reserve(c.attempt+f'-meta-{number:02d}',a.condition_id,a.root_commit,META_BYTES,str(uuid.uuid4()),purpose='analysis')
            ticket_path=c.pool.reserve(analysis_id,a.condition_id,a.root_commit,ANALYSIS_BYTES,str(uuid.uuid4()),purpose='analysis')
            ticket=h.read(ticket_path);state['metadata_ticket']={'path':str(meta),**record(meta)}
            state['analysis_ticket']={'path':str(ticket_path),**record(ticket_path)};save()
            if not a.analysis_only and not preexecuted:
                args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_main_axone_case.py')),
                    '--source-root',str(c.source),'--runtime',str(c.runtime),'--cache',str(c.cache),'--data-root',str(c.data),
                    '--root-commit',a.root_commit,'--condition-id',a.condition_id]
                if a.canonical_phase_pointer is not None:args+=['--canonical-phase-pointer',str(a.canonical_phase_pointer)]
                state['native_controller_started']=True;save()
                with (control/'native.stdout.log').open('xb') as stdout,(control/'native.stderr.log').open('xb') as stderr:
                    child=subprocess.run(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
                state['native_supervisor_returncode']=child.returncode
                h.need(child.returncode==0,'main_pipeline_native_failure_no_automatic_retry')
            native=verified_native(c,native_path,a.root_commit,a.condition_id)
            state['native_pointer']={'path':str(native_path),**record(native_path)};save()
            job_dir=control/'reader-job';job=None;stop=None;peak=0
            arguments=['--data-root',str(c.data),'--gate-pointer',str(native_path),'--archive-id',h.ARCHIVE,
                '--archive-adapter',str(c.source/(h.SCRIPTS+'Seal-Server15Attempt.py')),
                '--archive-adapter-sha256',h.sha((c.source/(h.SCRIPTS+'Seal-Server15Attempt.py')).read_bytes()),
                '--output',str(analysis),'--projection-root',str(scratch)]
            metadata=[control,c.data/'Experiments'/('dispatch-'+c.attempt),c.data/'Seals'/c.attempt,
                c.data/'Seals'/analysis_id,meta,ticket_path,c.data/'Reservations/MainDisk'/(c.attempt+'.json')]
            try:
                with OwnedWorker(python=sys.executable,entry=c.source/(h.SCRIPTS+'Analyze-Server15MainTraining.py'),arguments=arguments,
                    output=job_dir,memory_bytes=8*GIB,maximum_processes=8,maximum_wall_seconds=14400) as worker:
                    while True:
                        used=tree_bytes([analysis,scratch]);peak=max(peak,used)
                        stop=reader_guard(used,tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum)
                        job=worker.cancel() if stop else worker.poll()
                        if job is not None:break
                        time.sleep(.25)
            except BaseException:
                if (job_dir/'result.json').exists():job=h.read(job_dir/'result.json')
                state['reader_start_or_supervision_error']=traceback.format_exc()
            h.need(job is not None and job['all_processes_closed'] is True,'main_pipeline_reader_closure_unknown_reservation_retained')
            final_used=tree_bytes([analysis,scratch]);peak=max(peak,final_used)
            stop=stop or reader_guard(final_used,tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum)
            state.update(reader_job=job,reader_stop_reason=stop,peak_projection_and_result_bytes=peak)
            if not (analysis/'result.json').exists():
                analysis.mkdir(parents=True,exist_ok=True)
                (analysis/'result.json').write_text(json.dumps({'kind':'axone_main_training_analysis','schema_version':1,
                    'analysis_complete':False,'native_execution_verified':False,'model_executed':False,'classification_evaluated':False,
                    'reader_result_missing':True,'recorded_by':'main case dispatcher after actual worker closure',
                    'error':state.get('reader_start_or_supervision_error',stop or job['execution'])},indent=2)+'\n',encoding='utf-8')
            with redirect_stdout(io.StringIO()):
                c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=analysis_id,
                    maximum_bytes=64*GIB,maximum_files=1000000))
                analysis_path=c.data/'Seals'/analysis_id/'pointer.archive.json'
                c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=analysis_path,
                    maximum_bytes=64*GIB,maximum_files=1000000))
            pointer=h.read(analysis_path);state['analysis_pointer']={'path':str(analysis_path),**record(analysis_path)}
            if scratch.exists():state['cache_cleanup']=cache_storage.remove_verified(c.data,scratch,native_path,analysis_path,c.seal,job)
            state['analysis_quantity_commit']=c.pool.commit_analysis_closed(ticket['token'],pointer,job)
            h.need(not state['analysis_quantity_commit']['over_capacity'] and not state['analysis_quantity_commit']['exceeded_reservation'],
                'main_pipeline_analysis_quantity_over_capacity')
            if pointer['status']['analysis_complete'] is True and job['returncode']==0 and job['validity']=='valid' and stop is None:
                checked=h.training_analysis(c.data,analysis_path,c.seal,native)
                state.update(analysis_complete=True,training_complete=checked['result']['training']['exact'],
                    training_state=checked['result']['training']['state'],presentations=checked['result']['training']['presentations'])
        except BaseException:state['error']=traceback.format_exc()
        state['finished']=True;save()
        # No writes to this directory after its final seal. Retaining META_BYTES
        # is explicit and bounded (32.5 GiB for 260 first attempts).
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=control,role='analysis',seal_id=control.name,
                maximum_bytes=META_BYTES,maximum_files=1000000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/control.name/'pointer.archive.json',
                maximum_bytes=META_BYTES,maximum_files=1000000))
        return state

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--canonical-phase-pointer',type=Path);p.add_argument('--analysis-only',action='store_true')
    p.add_argument('--native-preexecuted',action='store_true',help='First reader after a genuinely closed ten-case group; launch no native model.')
    p.add_argument('--native-group-pointer',type=Path)
    p.add_argument('--analysis-number',type=int,default=1)
    p.add_argument('--prestart-recovery-plan',type=Path);p.add_argument('--prestart-recovery-bin-commit')
    p.add_argument('--auxiliary-producer-root')
    a=p.parse_args();state=run(a)
    print(json.dumps({k:state.get(k) for k in ('condition_id','analysis_complete','training_complete','error')}))
    return 0 if state['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
