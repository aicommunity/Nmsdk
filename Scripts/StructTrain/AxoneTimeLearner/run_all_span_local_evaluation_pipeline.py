"""One P6 local Native evaluation and a separately contained independent audit."""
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
from types import SimpleNamespace
import traceback
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as e
import main_evaluation_lineage as h
import main_evaluation_claim as claims
from main_capacity import DiskCapacity,record
from main_execution_budget import GIB,validate_limits
from windows_owned_worker import OwnedWorker

CONTROL=Path(r'C:\Projects\nmsdk-axone-control');CLAIMS=CONTROL/'all-span-local-evaluation-claims-v1'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
META=128*1024**2;MARGIN=4*1024**2


def ids(source):
    manifest=h.read(source/(e.TRAIN+'manifest.json'))
    values={r['id'] for r in manifest['conditions']}
    h.need(len(values)==50 and all(sum(v.startswith('span'+str(s)+'_') for v in values)==10 for s in e.SPANS),
        'local_pipeline_fifty_source_outcomes')
    return values


def analysis_number(only,number):
    h.need(type(number) is int and 1<=number<=99 and ((only and number>=2) or (not only and number==1)),
        'local_pipeline_analysis_attempt_number')


def guard_reason(metadata_bytes,free_bytes,minimum):
    if metadata_bytes>=META-MARGIN:return 'metadata_stop_threshold'
    if free_bytes<minimum:return 'minimum_free_disk_bytes'
    return None


def tree_bytes(paths):
    seen=set();total=0
    for path in paths:
        path=Path(path).absolute()
        if not path.exists():continue
        for item in ([path] if path.is_file() else [path,*path.rglob('*')]):
            h.need(not item.is_symlink() and not item.is_junction(),'local_pipeline_metadata_reparse')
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
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'local_pipeline_server_and_revision')
    source=a.source_root.resolve(strict=True);env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    env['PATH']=str(Path(GIT).parent)+os.pathsep+env.get('PATH','');os.environ.update({k:env[k] for k in
        ('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0','GIT_CONFIG_VALUE_0','GIT_CONFIG_KEY_1','GIT_CONFIG_VALUE_1','PATH')})
    h.need(subprocess.check_output([GIT,'-C',str(source),'rev-parse','HEAD'],env=env).decode().strip()==a.root_commit and
        not subprocess.check_output([GIT,'-C',str(source),'status','--porcelain','--untracked-files=all'],env=env).strip(),'local_pipeline_clean_frozen_source')
    index=h.read(source/(e.RUNTIME+'conditions.json'));wanted=ids(source)
    h.need(index['runtime_execution_allowed'] is True and index['protocol_id']==e.PROTOCOL and
        set(index['configurations'])==set(index['bound_condition_ids'])==wanted and a.condition_id in wanted,'local_pipeline_complete_bound_index')
    r=index['configurations'][a.condition_id];h.need(e.source_record(source,r['workspace_path'])==r,'local_pipeline_configuration_changed')
    config=h.read(source/r['workspace_path']);checked=e.runtime_configuration(source,config);validate_limits(config['execution_limits'])
    seal=h.load('local_pipeline_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data and
        Path(config['dispatch_claim_directory'])==CLAIMS,'local_pipeline_data_and_claim_scope')
    e.bound_admission(source,source,a.root_commit,data,config['declaration_admission'],seal)
    inputs=checked['inputs'];parent=e.parent(data,h.member(data,inputs['native_pointer_relative']),
        h.member(data,inputs['analysis_pointer_relative']),h.member(data,inputs['cold_analysis_pointer']['archive_relative']),seal)
    codec=h.load('local_pipeline_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    entry=e.training_entry(data,parent,a.condition_id,codec);matches=[r for r in inputs['cases'] if r['id']==a.condition_id]
    h.need(matches==[entry['entry']] and config['span_ms']==parent['span'] and config['training_condition_sha256']==h.sha(entry['condition_raw']) and
        e.pointer_record(data,parent['cold_path'],parent['cold_pointer'])==inputs['cold_analysis_pointer'],'local_pipeline_actual_training_parent')
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
        pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True)==data,'local_pipeline_quantity_registry')
    attempt=f'alme-{a.root_commit[:8]}-{sorted(index["configurations"]).index(a.condition_id):03d}-01'
    return SimpleNamespace(source=source,index=index,config=config,data=data,seal=seal,pool=pool,env=env,attempt=attempt,parent=parent,entry=entry)


def verified_native(c,path,root,condition_id):
    native=e.evaluation_case(c.data,path,c.seal)
    h.need(native['case_id']==condition_id and native['pointer']['attempt_relative']=='NativeChecks/'+c.attempt and
        h.read(native['gate']/'runtime.json')['source_closure']['root']['head']==root and
        h.read(native['gate']/'main-condition.json')==c.config,'local_pipeline_native_scope_or_config')
    source,_=h.checked_source(native);h.need(source==c.source,'local_pipeline_native_source')
    return native


def checked_analysis(result,c,native,condition_id,root):
    h.need(result.get('kind')=='axone_all_spans_local_m4_evaluation_analysis' and result.get('analysis_complete') is True and
        result.get('native_execution_verified') is True and result.get('classification_evaluated') is True and
        result.get('model_executed') is False and result.get('case_id')==condition_id and result.get('source_commit')==root,
        'local_pipeline_independent_analysis_scope')
    h.need(result['native_manifest_sha256']==native['pointer']['manifest']['sha256'] and
        result['producer_sha256']==record(c.source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluation.py'))['sha256'] and
        result['source_corpus_sha256']==c.config['corpus_sha256'],'local_pipeline_analysis_source_or_native')
    # A rejected classifier is a complete diagnostic outcome, not a failed run.
    outcome_scope(result)
    return result


def outcome_scope(result):
    h.need(type(result['training_complete']) is bool and type(result['calibration']['confirmed']) is bool and
        type(result['classifier_accepted_before_test']) is bool and type(result['diagnostic_evaluation']) is bool and
        result['classifier_accepted_before_test'] is (result['training_complete'] and result['calibration']['confirmed']) and
        result['diagnostic_evaluation'] is (not result['classifier_accepted_before_test']),'local_pipeline_diagnostic_classification')
    h.need(type(result['actual_evaluation_windows']) is int and result['actual_evaluation_windows'] in (283,300,317) and
        result['actual_samples']==result['actual_evaluation_windows']*30001,'local_pipeline_complete_sample_inventory')


def require_closed_readers(data,attempt):
    for folder in (data/'Experiments').glob('pipeline-'+attempt+'*'):
        job=folder/'reader-job'
        if job.exists():
            h.need((job/'result.json').is_file() and h.read(job/'result.json').get('all_processes_closed') is True,
                'local_pipeline_unresolved_prior_reader')


def run(a):
    preexecuted=reader_mode(a);c=context(a)
    analysis_id=c.attempt+f'-analysis-{a.analysis_number:02d}';analysis=c.data/'Experiments'/analysis_id
    output=c.data/'Experiments'/('pipeline-'+c.attempt+('' if not a.analysis_only else f'-audit-{a.analysis_number:02d}'))
    native_path=c.data/'Seals'/c.attempt/'pointer.archive.json'
    h.need(not analysis.exists() and not output.exists() and not (c.data/'Seals'/analysis_id).exists(),'local_pipeline_fresh_analysis_output')
    with exclusive_dispatch(CONTROL/'local-evaluation-admission-worker.lock'):
        h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'local_pipeline_unresolved_native_group')
        native_bytes=0 if (a.analysis_only or preexecuted) else c.config['execution_limits']['maximum_primary_bytes']+GIB
        h.need(shutil.disk_usage(c.data).free>=c.config['execution_limits']['minimum_free_bytes']+native_bytes+META,'local_pipeline_free_disk_preflight')
        with c.pool.transaction() as db:q=c.pool.quantities(db)
        h.need(q['capacity_bytes']-q['committed_bytes']-q['reserved_bytes']>=native_bytes+META,'local_pipeline_quantity_preflight')
        group_admission=None
        if a.analysis_only or preexecuted:
            require_closed_readers(c.data,c.attempt)
            verified_native(c,native_path,a.root_commit,a.condition_id)
            binding={'case_id':a.condition_id,'native_pointer':{'manifest_sha256':c.parent['native']['pointer']['manifest']['sha256']},
                'archive':{'raw_sha256':c.entry['entry']['archive']['raw_sha256']}}
            claims.existing(CLAIMS,a.condition_id,binding,a.root_commit,c.attempt,protocol_id=e.PROTOCOL)
            if preexecuted:
                from Scripts.StructTrain.AxoneTimeLearner.local_evaluation_group_state import verify
                group_admission=verify(c.data,a.native_group_pointer,c.seal,a.root_commit,c.source,a.condition_id)
        else:h.need(not (c.data/'NativeChecks'/c.attempt).exists() and not native_path.exists() and
            not (c.data/'Experiments'/('dispatch-'+c.attempt)).exists(),'local_pipeline_no_native_retry')
        output.mkdir();state={'kind':'axone_all_span_local_evaluation_pipeline','schema_version':1,'condition_id':a.condition_id,
            'root_commit':a.root_commit,'attempt_id':c.attempt,'analysis_id':analysis_id,'analysis_only':a.analysis_only,
            'native_preexecuted':preexecuted,'group_admission':group_admission,
            'analysis_complete':False,'native_controller_started':False,'native_process_closure_verified':False,
            'independent_evaluation_audit_complete':False,'finished':False,'scientific_matrix_complete':False,
            'metadata_reservation_automatically_released':False}
        def save():(output/'result.json').write_bytes(e.encoded(state))
        save()
        try:
            ticket=c.pool.reserve(c.attempt+f'-pipeline-{a.analysis_number:02d}-metadata',a.condition_id+'_pipeline_metadata',
                a.root_commit,META,str(uuid.uuid4()));state['metadata_ticket']={'path':str(ticket),**record(ticket)};save()
            if not a.analysis_only and not preexecuted:
                args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_all_span_local_evaluation_case.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime.resolve(strict=True)),
                    '--cache',str(a.cache.resolve(strict=True)),'--root-commit',a.root_commit,'--condition-id',a.condition_id]
                state['native_controller_started']=True;save()
                with (output/'native.stdout.log').open('xb') as stdout,(output/'native.stderr.log').open('xb') as stderr:
                    child=subprocess.run(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
                state['native_supervisor_returncode']=child.returncode;save()
                h.need(child.returncode==0,'local_pipeline_native_failure_no_automatic_retry')
            native=verified_native(c,native_path,a.root_commit,a.condition_id)
            state.update(native_process_closure_verified=True,native_pointer={'path':str(native_path),**record(native_path)});save()
            adapter=c.source/(h.SCRIPTS+'Seal-Server15Attempt.py')
            arguments=['--data-root',str(c.data),'--gate-pointer',str(native_path),'--archive-adapter',str(adapter),
                '--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(analysis)]
            paths=[output,analysis,ticket,c.data/'Experiments'/('dispatch-'+c.attempt),c.data/'Seals'/c.attempt,c.data/'Seals'/analysis_id,
                c.data/'Reservations/MainDisk'/(c.attempt+'.json')]
            stop=None;peak=0;job=None
            try:
                with OwnedWorker(python=sys.executable,entry=c.source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluation.py'),
                    arguments=arguments,output=output/'reader-job',memory_bytes=8*GIB,maximum_processes=8,maximum_wall_seconds=14400) as worker:
                    while True:
                        size=tree_bytes(paths);peak=max(peak,size)
                        stop=guard_reason(size,shutil.disk_usage(c.data).free,c.config['execution_limits']['minimum_free_bytes'])
                        job=worker.cancel() if stop else worker.poll()
                        if job is not None:break
                        time.sleep(.25)
            finally:
                if (output/'reader-job/result.json').exists():
                    job=h.read(output/'reader-job/result.json');state['reader_job']=job
            h.need(job is not None and job['all_processes_closed'] is True,'local_pipeline_reader_closure_unknown_reservation_retained')
            size=tree_bytes(paths);peak=max(peak,size)
            stop=stop or guard_reason(size,shutil.disk_usage(c.data).free,c.config['execution_limits']['minimum_free_bytes'])
            state.update(reader_job=job,metadata_peak_bytes=peak,metadata_stop_reason=stop,final_guard_after_job_closure=True);save()
            if (analysis/'result.json').exists():
                with redirect_stdout(io.StringIO()):
                    c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=analysis_id,
                        maximum_bytes=META,maximum_files=10000))
                    c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/analysis_id/'pointer.archive.json',
                        maximum_bytes=META,maximum_files=10000))
                state['analysis_pointer']={'path':str(c.data/'Seals'/analysis_id/'pointer.archive.json'),**record(c.data/'Seals'/analysis_id/'pointer.archive.json')};save()
            h.need(job['validity']=='valid' and job['execution']=='completed' and job['returncode']==0 and stop is None,
                'local_pipeline_independent_reader_failed_without_native_replay')
            h.verified_pointer(c.data,c.data/'Seals'/analysis_id/'pointer.archive.json',c.seal,False)
            result=checked_analysis(h.read(analysis/'result.json'),c,native,a.condition_id,a.root_commit)
            verified_native(c,native_path,a.root_commit,a.condition_id)
            state.update(analysis_complete=True,independent_evaluation_audit_complete=True,classification_evaluated=True,
                classifier_accepted_before_test=result['classifier_accepted_before_test'],diagnostic_evaluation=result['diagnostic_evaluation'])
        except Exception:state['error']=traceback.format_exc()
        state['finished']=True;state['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
                maximum_bytes=META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/output.name/'pointer.archive.json',
                maximum_bytes=META,maximum_files=10000))
        return state


def reader_mode(a):
    analysis_number(a.analysis_only,a.analysis_number)
    value=getattr(a,'native_preexecuted',False)
    h.need(type(value) is bool and (not value or (not a.analysis_only and a.analysis_number==1 and
        getattr(a,'native_group_pointer',None) is not None)),'local_pipeline_first_group_reader_mode')
    h.need(value or getattr(a,'native_group_pointer',None) is None,'local_pipeline_unused_group_pointer')
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('runtime','cache'):p.add_argument('--'+name,type=Path)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--native-preexecuted',action='store_true');p.add_argument('--native-group-pointer',type=Path)
    p.add_argument('--analysis-only',action='store_true');p.add_argument('--analysis-number',type=int,default=1);a=p.parse_args()
    h.need(a.analysis_only or a.native_preexecuted or (a.runtime is not None and a.cache is not None),'local_pipeline_runtime_required')
    state=run(a);print(json.dumps({k:state.get(k) for k in ('condition_id','analysis_complete','error')}))
    return 0 if state['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
