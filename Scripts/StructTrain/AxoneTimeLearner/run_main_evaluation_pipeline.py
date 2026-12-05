"""One main P6 execution and an independent reader; Train is never executed."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timezone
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
import bind_main_axone_evaluation as binder
import generate_main_axone_evaluation_source as generator
import main_evaluation_claim as claims
import main_evaluation_lineage as h
from main_capacity import DiskCapacity, record
from main_execution_budget import GIB, validate_limits
from windows_owned_worker import OwnedWorker

CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
CLAIMS=CONTROL/'main-evaluation-claims-v1'
META=128*1024**2
MARGIN=4*1024**2


def analysis_number(only,number):
    h.need(type(only) is bool and type(number) is int and 1<=number<=99 and
        ((only and number>=2) or (not only and number==1)), 'main_eval_pipeline_analysis_number')


def guard_reason(size,free,minimum):
    if size>=META-MARGIN:return 'main_eval_pipeline_metadata_threshold'
    if free<minimum:return 'main_eval_pipeline_free_disk_threshold'
    return None


def tree_bytes(paths):
    seen=set();total=0
    for path in paths:
        path=Path(path).absolute()
        if not path.exists():continue
        for item in ([path] if path.is_file() else [path,*path.rglob('*')]):
            h.need(not item.is_symlink() and not item.is_junction(),'main_eval_pipeline_metadata_reparse')
            actual=item.resolve(strict=True)
            if actual in seen:continue
            seen.add(actual)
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


def dispatch_lock(attempt,read_only):
    h.need(type(read_only) is bool and re.fullmatch('[a-z0-9-]+',attempt),'main_eval_pipeline_dispatch_lock_identity')
    return CONTROL/('main-evaluation-reader-'+attempt+'.lock' if read_only else 'local-evaluation-admission-worker.lock')


def context(a):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),
        'main_eval_pipeline_server_and_source')
    source=a.source_root.resolve(strict=True)
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    env['PATH']=str(Path(binder.GIT).parent)+os.pathsep+env.get('PATH','')
    os.environ.update({k:env[k] for k in ('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0','GIT_CONFIG_VALUE_0',
        'GIT_CONFIG_KEY_1','GIT_CONFIG_VALUE_1','PATH')})
    h.need(binder.git(source,'rev-parse','HEAD')==a.root_commit and
        not binder.git(source,'status','--porcelain','--untracked-files=all'),'main_eval_pipeline_clean_frozen_source')
    index=h.read(source/binder.INDEX)
    h.need(index['runtime_execution_allowed'] is True and index['protocol_id']=='P6-main-axone-evaluation-v3' and
        len(index['configurations'])==260 and len(set(index['bound_condition_ids']))==len(index['bound_condition_ids']) and
        a.condition_id in index['bound_condition_ids'] and a.condition_id in index['configurations'],
        'main_eval_pipeline_bound_case_required')
    config=binder.declared_document(source,index['configurations'][a.condition_id])
    condition=binder.declared_document(source,config['source_condition_record'])
    corpus=binder.declared_document(source,config['corpus_record'])
    generator.validate(config,condition,corpus);validate_limits(config['execution_limits'])
    seal=h.load('main_eval_pipeline_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data and
        Path(config['dispatch_claim_directory'])==CLAIMS,'main_eval_pipeline_data_and_claim_scope')
    external={r['name']:r for r in config['external_data_inputs']}
    h.need(len(external)==len(config['external_data_inputs']),'main_eval_pipeline_duplicate_external_input')
    for r in external.values():
        path=Path(r['path']).resolve(strict=True)
        h.need(path.is_relative_to(data) and record(path)=={k:r[k] for k in ('bytes','sha256')},
            'main_eval_pipeline_external_input_changed')
    binder.declaration_admission(source,source,a.root_commit,data,Path(external['declaration_admission']['path']),seal,generator)
    parent=binder.bound_parent(source,data,a.condition_id,config['training_binding'],seal)
    h.need(parent['binding']==config['training_binding'] and parent['parent']['case_id']==a.condition_id,
        'main_eval_pipeline_parent_changed')
    h.need(parent['source_isi_s']==corpus['target']['isi_s'],'main_eval_pipeline_parent_source_intervals')
    protocol=h.read(source/binder.PROTOCOL)
    h.need(protocol['kind']=='axone_main_evaluation_contract' and protocol['runtime_execution_allowed'] is True and
        protocol['one_guarded_condition_per_process_required'] is True and protocol['maximum_evaluation_windows']==317 and
        a.condition_id in protocol['bound_condition_ids'] and index['configurations'][a.condition_id] in protocol['source_records'],
        'main_eval_pipeline_protocol_scope')
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
        pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True)==data,'main_eval_pipeline_quantity_registry')
    attempt=f'ae-{a.root_commit[:8]}-{list(index["configurations"]).index(a.condition_id):03d}-01'
    return SimpleNamespace(source=source,data=data,index=index,config=config,condition=condition,corpus=corpus,
        seal=seal,pool=pool,parent=parent,env=env,attempt=attempt)


def verified_native(c,path,root,selected):
    native=h.native_case(c.data,path,c.seal,'evaluation')
    h.need(native['case_id']==selected and native['pointer']['attempt_relative']=='NativeChecks/'+c.attempt and
        h.read(native['gate']/'runtime.json')['source_closure']['root']['head']==root and
        h.read(native['gate']/'main-condition.json')==c.config,'main_eval_pipeline_native_scope')
    source,_=h.checked_source(native)
    h.need(source==c.source,'main_eval_pipeline_native_source')
    return native


def outcome_scope(result):
    captured=result.get('source_training_native_execution_verified',True)
    h.need(type(result['source_training_complete']) is bool and type(result['calibration']['confirmed']) is bool and type(captured) is bool and
        result['classifier_accepted_before_test'] is (result['source_training_complete'] and captured and result['calibration']['confirmed']) and
        result['diagnostic_evaluation'] is (not result['classifier_accepted_before_test']),
        'main_eval_pipeline_diagnostic_scope')
    if not captured:
        from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import CASES,KIND
        h.need(result.get('training_parent_provenance')==KIND and result.get('case_id') in CASES and
            result.get('diagnostic_due_to_parent_capture') is True,'main_eval_pipeline_retained_parent_scope')
    h.need(type(result['actual_windows']) is int and result['actual_windows'] in (283,300,317) and
        type(result['actual_samples']) is int and result['actual_samples']==result['actual_windows']*30001 and
        result['cold_target_replay_all_samples_equal'] is True,'main_eval_pipeline_complete_windows')
    for field,total in [('independent_counts',257),('historical_counts',8)]:
        counts=result[field]
        h.need(all(type(counts[k]) is int and counts[k]>=0 for k in ('TP','FP','FN','TN')) and
            sum(counts[k] for k in ('TP','FP','FN','TN'))==total,'main_eval_pipeline_confusion_inventory')
    h.need(result['independent_counts']['TP']+result['independent_counts']['FN']==1 and
        result['independent_counts']['FP']+result['independent_counts']['TN']==256 and
        result['historical_counts']['TP']+result['historical_counts']['FN']==1 and
        result['historical_counts']['FP']+result['historical_counts']['TN']==7,
        'main_eval_pipeline_independent_panel')


def checked_analysis(result,c,native,selected):
    h.need(result.get('kind')=='axone_main_evaluation_analysis' and result.get('analysis_complete') is True and
        result.get('native_execution_verified') is True and result.get('classification_evaluated') is True and
        result.get('model_executed') is False and result.get('case_id')==selected,
        'main_eval_pipeline_independent_analysis_scope')
    b=c.config['training_binding']
    from Scripts.StructTrain.AxoneTimeLearner.main_recovered_evaluation import lineage_parents
    original,original_analysis=lineage_parents(b)
    h.need(result['native_manifest_sha256']==native['pointer']['manifest']['sha256'] and
        result['parent_native_manifest_sha256']==b['native_pointer']['manifest_sha256'] and
        result['parent_analysis_manifest_sha256']==b['analysis_pointer']['manifest_sha256'] and
        result['original_training_native_manifest_sha256']==original and
        result['original_training_analysis_manifest_sha256']==original_analysis and
        result['training_parent_provenance']==b.get('provenance_kind','direct_training_v1') and
        result.get('source_training_native_execution_verified',True) is b.get('training_native_execution_verified',True) and
        result['source_training_complete'] is b['training_complete'] and
        result['source_training_state']==b['training_state'] and
        result['source_input_fingerprint_sha256']==c.condition['input_fingerprint_sha256'] and
        result['producer_sha256']==record(c.source/(h.SCRIPTS+'Analyze-Server15MainEvaluation.py'))['sha256'],
        'main_eval_pipeline_analysis_parent_or_producer')
    outcome_scope(result);return result


def auxiliary_producer(source,root_commit):
    """An explicit published reader dispatcher may accompany an unchanged SDK."""
    producer=Path(__file__).resolve();name=h.SCRIPTS+producer.name
    raw=producer.read_bytes()
    if raw.replace(b'\r\n',b'\n')==(Path(source)/name).read_bytes().replace(b'\r\n',b'\n'):return None
    h.need(re.fullmatch('[0-9a-f]{40}',root_commit or ''),'main_eval_pipeline_auxiliary_commit_required')
    published=subprocess.check_output([binder.GIT,'-C',str(CONTROL.parent/'nmsdk-axone-timelearner'),
        'show',root_commit+':'+name],creationflags=0x08000000)
    h.need(raw.replace(b'\r\n',b'\n')==published,'main_eval_pipeline_auxiliary_not_published')
    return dict(root_commit=root_commit,workspace_path=name,**record(producer),compiled_sdk_modified=False,
        reader_executes_models=False)


def require_closed_readers(data,attempt):
    for folder in (data/'Experiments').glob('pipeline-'+attempt+'*'):
        job=folder/'reader-job'
        if job.exists():
            h.need((job/'result.json').is_file(),'main_eval_pipeline_unresolved_prior_reader')
            previous=h.read(job/'result.json')
            h.need(previous.get('kind')=='axone_windows_owned_worker_result' and previous.get('schema_version')==1 and
                previous.get('ownership_scope')=='bound_windows_worker_job' and previous.get('all_processes_closed') is True,
                'main_eval_pipeline_unresolved_prior_reader')


def checked_reader_job(job):
    h.need(job.get('kind')=='axone_windows_owned_worker_result' and job.get('schema_version')==1 and
        job.get('ownership_scope')=='bound_windows_worker_job' and job.get('all_processes_closed') is True and
        job.get('execution')=='completed' and job.get('validity')=='valid' and type(job.get('returncode')) is int and
        job['returncode']==0 and job.get('child_resumed') is True and job.get('descendants_terminated') is False and
        job.get('loaded_native_files_captured_by_this_wrapper') is False,
        'main_eval_pipeline_reader_failed_without_native_replay')


def reader_mode(a):
    analysis_number(a.analysis_only,a.analysis_number)
    preexecuted=getattr(a,'native_preexecuted',False)
    h.need(type(preexecuted) is bool and (not preexecuted or (not a.analysis_only and a.analysis_number==1 and
        getattr(a,'native_group_pointer',None) is not None)),'main_eval_pipeline_first_group_reader_mode')
    h.need(preexecuted or getattr(a,'native_group_pointer',None) is None,'main_eval_pipeline_unused_group_pointer')
    return preexecuted


def run(a):
    preexecuted=reader_mode(a);c=context(a)
    auxiliary=auxiliary_producer(c.source,getattr(a,'auxiliary_producer_root',None))
    number=a.analysis_number;analysis_id=c.attempt+f'-analysis-{number:02d}'
    analysis=c.data/'Experiments'/analysis_id;native_path=c.data/'Seals'/c.attempt/'pointer.archive.json'
    output=c.data/'Experiments'/('pipeline-'+c.attempt+('' if not a.analysis_only else f'-audit-{number:02d}'))
    h.need(not analysis.exists() and not output.exists() and not (c.data/'Seals'/analysis_id).exists(),
        'main_eval_pipeline_fresh_output')
    read_only=a.analysis_only or preexecuted
    h.need(auxiliary is None or read_only,'main_eval_pipeline_auxiliary_reader_only')
    with exclusive_dispatch(dispatch_lock(c.attempt,read_only)):
        h.need(read_only or not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'main_eval_pipeline_unresolved_native_group')
        native_bytes=0 if (a.analysis_only or preexecuted) else c.config['execution_limits']['maximum_primary_bytes']+GIB
        minimum=c.config['execution_limits']['minimum_free_bytes']
        with c.pool.transaction() as db:q=c.pool.quantities(db)
        h.need(q['capacity_bytes']-q['reserved_bytes']-q['committed_bytes']>=native_bytes+2*META and
            shutil.disk_usage(c.data).free>=minimum+native_bytes+2*META,'main_eval_pipeline_aggregate_storage')
        group_admission=None
        if a.analysis_only or preexecuted:
            require_closed_readers(c.data,c.attempt);verified_native(c,native_path,a.root_commit,a.condition_id)
            from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_first_execution as first_execution
            first_execution.existing(c,a.root_commit)
            if preexecuted:
                from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_group_state import verify
                group_admission=verify(c.data,a.native_group_pointer,c.seal,a.root_commit,c.source,a.condition_id)
        else:
            key,_=claims.primary_identity(a.condition_id,c.config['training_binding'])
            h.need(not (CLAIMS/key).exists() and not (c.data/'NativeChecks'/c.attempt).exists() and
                not native_path.exists() and not (c.data/'Experiments'/('dispatch-'+c.attempt)).exists(),
                'main_eval_pipeline_existing_primary_no_retry')
        output.mkdir()
        state=dict(kind='axone_main_evaluation_pipeline',schema_version=1,condition_id=a.condition_id,
            root_commit=a.root_commit,attempt_id=c.attempt,analysis_id=analysis_id,analysis_only=a.analysis_only,
            native_preexecuted=preexecuted,group_admission=group_admission,
            analysis_complete=False,native_controller_started=False,native_process_closure_verified=False,
            independent_evaluation_audit_complete=False,classification_evaluated=False,finished=False,
            training_executed_by_pipeline=False,metadata_reservation_automatically_released=False)
        if auxiliary is not None:state['auxiliary_pipeline_producer']=auxiliary
        def save():(output/'result.json').write_text(json.dumps(state,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        save();job=None
        try:
            meta=c.pool.reserve(output.name,a.condition_id,a.root_commit,META,str(uuid.uuid4()),purpose='analysis')
            ticket_path=c.pool.reserve(analysis_id,a.condition_id,a.root_commit,META,str(uuid.uuid4()),purpose='analysis')
            ticket=h.read(ticket_path)
            state.update(metadata_ticket={'path':str(meta),**record(meta)},analysis_ticket={'path':str(ticket_path),**record(ticket_path)})
            save()
            if not a.analysis_only and not preexecuted:
                args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_main_axone_evaluation_case.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime.resolve(strict=True)),
                    '--cache',str(a.cache.resolve(strict=True)),'--root-commit',a.root_commit,'--condition-id',a.condition_id]
                state['native_controller_started']=True;save()
                with (output/'native.stdout.log').open('xb') as stdout,(output/'native.stderr.log').open('xb') as stderr:
                    child=subprocess.run(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
                state['native_supervisor_returncode']=child.returncode;save()
                h.need(child.returncode==0,'main_eval_pipeline_native_failure_no_retry')
            native=verified_native(c,native_path,a.root_commit,a.condition_id)
            state.update(native_process_closure_verified=True,native_pointer={'path':str(native_path),**record(native_path)});save()
            adapter=c.source/(h.SCRIPTS+'Seal-Server15Attempt.py')
            arguments=['--data-root',str(c.data),'--gate-pointer',str(native_path),'--archive-adapter',str(adapter),
                '--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(analysis)]
            paths=[output,analysis,ticket_path,meta,c.data/'Seals'/analysis_id]
            stop=None;peak=0
            try:
                with OwnedWorker(python=sys.executable,entry=c.source/(h.SCRIPTS+'Analyze-Server15MainEvaluation.py'),
                    arguments=arguments,output=output/'reader-job',memory_bytes=8*GIB,maximum_processes=8,maximum_wall_seconds=14400) as worker:
                    while True:
                        size=tree_bytes(paths);peak=max(peak,size)
                        stop=guard_reason(size,shutil.disk_usage(c.data).free,minimum)
                        job=worker.cancel() if stop else worker.poll()
                        if job is not None:break
                        time.sleep(.25)
            finally:
                if (output/'reader-job/result.json').exists():
                    job=h.read(output/'reader-job/result.json');state['reader_job']=job;save()
            h.need(job is not None and job['all_processes_closed'] is True,
                'main_eval_pipeline_reader_closure_unknown_reservation_retained')
            stop=stop or guard_reason(tree_bytes(paths),shutil.disk_usage(c.data).free,minimum)
            state.update(reader_job=job,metadata_peak_bytes=peak,metadata_stop_reason=stop);save()
            h.need((analysis/'result.json').is_file(),'main_eval_pipeline_reader_missing_terminal_result')
            with redirect_stdout(io.StringIO()):
                c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=analysis_id,
                    maximum_bytes=META,maximum_files=10000))
                c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,
                    verify_pointer=c.data/'Seals'/analysis_id/'pointer.archive.json',maximum_bytes=META,maximum_files=10000))
            pointer_path=c.data/'Seals'/analysis_id/'pointer.archive.json';pointer=h.read(pointer_path)
            state['analysis_pointer']={'path':str(pointer_path),**record(pointer_path)}
            state['analysis_quantity_commit']=c.pool.commit_analysis_closed(ticket['token'],pointer,job);save()
            h.need(not state['analysis_quantity_commit']['over_capacity'] and
                not state['analysis_quantity_commit']['exceeded_reservation'],'main_eval_pipeline_analysis_quantity_overrun')
            checked_reader_job(job)
            h.need(stop is None,'main_eval_pipeline_reader_output_or_disk_threshold')
            h.verified_pointer(c.data,pointer_path,c.seal,False)
            result=checked_analysis(h.read(analysis/'result.json'),c,native,a.condition_id)
            verified_native(c,native_path,a.root_commit,a.condition_id)
            state.update(analysis_complete=True,independent_evaluation_audit_complete=True,classification_evaluated=True,
                classifier_accepted_before_test=result['classifier_accepted_before_test'],diagnostic_evaluation=result['diagnostic_evaluation'])
        except Exception:state['error']=traceback.format_exc()
        state.update(finished=True,finished_utc=datetime.now(timezone.utc).isoformat());save()
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
                maximum_bytes=META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/output.name/'pointer.archive.json',
                maximum_bytes=META,maximum_files=10000))
        return state


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('runtime','cache'):p.add_argument('--'+name,type=Path)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--native-preexecuted',action='store_true');p.add_argument('--native-group-pointer',type=Path)
    p.add_argument('--analysis-only',action='store_true');p.add_argument('--analysis-number',type=int,default=1)
    p.add_argument('--auxiliary-producer-root');a=p.parse_args()
    h.need(a.analysis_only or a.native_preexecuted or (a.runtime is not None and a.cache is not None),'main_eval_pipeline_runtime_required')
    state=run(a);print(json.dumps({k:state.get(k) for k in ('condition_id','analysis_complete','error')}))
    return 0 if state['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
