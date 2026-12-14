"""Run all fifty P6 local outcomes, then independently join their closed audits."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import io
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
import traceback
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_all_span_local_evaluation_pipeline as p
from main_capacity import record
from windows_owned_worker import OwnedWorker,_Windows,exited_process_times

e=p.e;h=p.h
METHODS=('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')


def ordered(values):
    values=list(values);wanted=[f'span{s}_{state}_{method}' for s in e.SPANS for state in ('uniform','hetero') for method in METHODS]
    h.need(len(values)==len(set(values)) and set(values)<=set(wanted),'local_batch_known_unique_conditions')
    return [value for value in wanted if value in set(values)]


def attempt(index,root,key):
    h.need(key in index['configurations'],'local_batch_unknown_condition')
    return f'alme-{root[:8]}-{sorted(index["configurations"]).index(key):03d}-01'


def complete(c,key,root):
    identity=attempt(c.index,root,key);primary=c.data/'Experiments'/('pipeline-'+identity)
    folders=[primary,*sorted((c.data/'Experiments').glob('pipeline-'+identity+'-audit-*'),reverse=True)]
    for folder in folders:
        pointer_path=c.data/'Seals'/folder.name/'pointer.archive.json'
        if not pointer_path.exists():continue
        if h.read(pointer_path)['status'].get('analysis_complete') is not True:continue
        pointer=h.verified_pointer(c.data,pointer_path,c.seal,False);state=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(pointer['attempt_relative']=='Experiments/'+folder.name and state.get('kind')=='axone_all_span_local_evaluation_pipeline' and
            state.get('condition_id')==key and state.get('root_commit')==root and state.get('attempt_id')==identity and
            all(state.get(k) is True for k in ('analysis_complete','finished','native_process_closure_verified',
                'independent_evaluation_audit_complete','classification_evaluated')),'local_batch_closed_pipeline_scope')
        job=state['reader_job'];h.need(job['all_processes_closed'] is True and job['validity']=='valid' and job['execution']=='completed' and
            job['returncode']==0 and state['metadata_stop_reason'] is None,'local_batch_reader_actual_closure')
        native_path=c.data/'Seals'/identity/'pointer.archive.json';native=e.evaluation_case(c.data,native_path,c.seal)
        source,declared=h.checked_source(native)
        h.need(source==c.source and native['case_id']==key and native['pointer']['attempt_relative']=='NativeChecks/'+identity and
            h.read(native['gate']/'runtime.json')['source_closure']['root']['head']==root,'local_batch_native_source_or_case')
        config=h.source_document(source,declared,c.index['configurations'][key]);checked=e.runtime_configuration(source,config,declared)
        h.need(h.read(native['gate']/'main-condition.json')==config,'local_batch_executed_condition')
        inputs=checked['inputs'];parent=e.parent(c.data,h.member(c.data,inputs['native_pointer_relative']),
            h.member(c.data,inputs['analysis_pointer_relative']),h.member(c.data,inputs['cold_analysis_pointer']['archive_relative']),c.seal)
        e.bound_admission(source,source,root,c.data,config['declaration_admission'],c.seal)
        codec=h.load('local_batch_parent_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        trained=e.training_entry(c.data,parent,key,codec);matches=[r for r in inputs['cases'] if r['id']==key]
        h.need(matches==[trained['entry']] and config['training_condition_sha256']==h.sha(trained['condition_raw']),'local_batch_parent_archive')
        analysis_record=state['analysis_pointer'];analysis_path=Path(analysis_record['path']).resolve(strict=True)
        h.need(analysis_path.is_relative_to(c.data/'Seals') and record(analysis_path)=={k:analysis_record[k] for k in ('bytes','sha256')},
            'local_batch_analysis_pointer_changed')
        ap=h.verified_pointer(c.data,analysis_path,c.seal,False);row=h.read(h.member(c.data,ap['attempt_relative'])/'result.json')
        p.checked_analysis(row,SimpleNamespace(source=source,config=config),native,key,root)
        h.need(row['native_pointer_relative']==native_path.relative_to(c.data).as_posix() and
            row['parent_native_manifest_sha256']==parent['native']['pointer']['manifest']['sha256'] and
            row['parent_analysis_manifest_sha256']==parent['analysis_pointer']['manifest']['sha256'] and
            row['training_complete'] is trained['entry']['training_complete'] and row['training_state']==trained['entry']['training_state'],
            'local_batch_analysis_parent_binding')
        dependencies=row['reader_dependencies'];h.need(dependencies,'local_batch_reader_dependencies_empty')
        for r in dependencies:
            h.need(h.sha(h.member(source,r['workspace_path']).read_bytes().replace(b'\r\n',b'\n'))==r['canonical_lf_sha256'],
                'local_batch_loaded_reader_dependency_changed')
        return {'case_id':key,'span_ms':config['span_ms'],'native_pointer':{'path':str(native_path),**record(native_path)},
            'native_manifest_sha256':native['pointer']['manifest']['sha256'],
            'analysis_pointer':{'path':str(analysis_path),**record(analysis_path)},'training_complete':row['training_complete'],
            'classifier_accepted_before_test':row['classifier_accepted_before_test'],'diagnostic_evaluation':row['diagnostic_evaluation'],
            'actual_evaluation_windows':row['actual_evaluation_windows'],'actual_samples':row['actual_samples']}
    h.need(not any(folder.exists() for folder in folders) and not (c.data/'NativeChecks'/identity).exists() and
        not (c.data/'Experiments'/('dispatch-'+identity)).exists() and not (c.data/'Seals'/identity).exists(),
        'local_batch_incomplete_primary_requires_analysis_or_recovery')
    return None


def check_summary(row,c,cases):
    h.need(row.get('kind')=='axone_all_spans_local_m4_evaluation_summary' and row.get('analysis_complete') is True and
        row.get('model_executed') is False and row.get('condition_count')==row.get('verified_native_cases')==50 and
        Path(row['windows_source_root']).resolve(strict=True)==c.source and
        row['producer_sha256']==record(c.source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluationSummary.py'))['sha256'],
        'local_batch_independent_summary_scope')
    expected={v['case_id']:v for v in cases};h.need(len(expected)==50 and len(row['parents'])==50,'local_batch_summary_fifty_parents')
    parents={v['case_id']:v for v in row['parents']};h.need(set(parents)==set(expected),'local_batch_summary_case_set')
    for key,value in parents.items():
        original=expected[key]
        h.need(value['analysis_pointer']==Path(original['analysis_pointer']['path']).relative_to(c.data).as_posix() and
            value['analysis_pointer_sha256']==original['analysis_pointer']['sha256'] and
            value['native_pointer']==Path(original['native_pointer']['path']).relative_to(c.data).as_posix() and
            value['native_manifest_sha256']==original['native_manifest_sha256'],
            'local_batch_summary_pointer_binding')
    h.need(row['actual_windows']==sum(v['actual_evaluation_windows'] for v in cases) and
        row['actual_samples']==sum(v['actual_samples'] for v in cases),'local_batch_summary_sample_inventory')
    h.need(row['classifiers_accepted']==sum(v['classifier_accepted_before_test'] for v in cases) and
        row['diagnostic_outcomes']==sum(v['diagnostic_evaluation'] for v in cases),'local_batch_summary_acceptance_counts')
    h.need(len(row['conditions'])==50 and {v['case_id'] for v in row['conditions']}==set(expected),'local_batch_summary_metric_case_set')
    for metric in row['conditions']:
        h.need(all(metric[k]==expected[metric['case_id']][k] for k in ('training_complete','classifier_accepted_before_test',
            'diagnostic_evaluation','actual_evaluation_windows','actual_samples')),'local_batch_summary_metric_binding')


def require_closed_summaries(output):
    for job in output.glob('summary-job-*'):
        h.need((job/'result.json').is_file() and h.read(job/'result.json').get('all_processes_closed') is True,
            'local_batch_unresolved_summary_job')


def guard(c,output,extra=()):
    reason=p.guard_reason(p.tree_bytes([output,*extra]),shutil.disk_usage(c.data).free,64*p.GIB)
    h.need(reason is None,'local_batch_'+str(reason))


def summarize(a,c,output,state,save):
    require_closed_summaries(output)
    identity=output.name+f'-summary-{a.summary_number:02d}';analysis=c.data/'Experiments'/identity
    pointer_path=c.data/'Seals'/identity/'pointer.archive.json'
    if pointer_path.exists():
        ptr=h.verified_pointer(c.data,pointer_path,c.seal,False);row=h.read(h.member(c.data,ptr['attempt_relative'])/'result.json')
        check_summary(row,c,state['cases']);return {'path':str(pointer_path),**record(pointer_path)}
    h.need(not analysis.exists() and not (output/f'summary-job-{a.summary_number:02d}').exists(),'local_batch_fresh_summary_attempt')
    adapter=c.source/(h.SCRIPTS+'Seal-Server15Attempt.py');args=['--data-root',str(c.data),'--archive-adapter',str(adapter),
        '--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(analysis),'--analysis-pointers']
    args += [v['analysis_pointer']['path'] for v in state['cases']]
    paths=[output,analysis,pointer_path.parent];stop=None;job=None;peak=0
    with OwnedWorker(python=sys.executable,entry=c.source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluationSummary.py'),arguments=args,
        output=output/f'summary-job-{a.summary_number:02d}',memory_bytes=8*p.GIB,maximum_processes=8,maximum_wall_seconds=14400) as worker:
        while True:
            used=p.tree_bytes(paths);peak=max(peak,used);stop=p.guard_reason(used,shutil.disk_usage(c.data).free,64*p.GIB)
            job=worker.cancel() if stop else worker.poll()
            if job is not None:break
            time.sleep(.25)
    used=p.tree_bytes(paths);peak=max(peak,used);stop=stop or p.guard_reason(used,shutil.disk_usage(c.data).free,64*p.GIB)
    state['summary_job']=job;state['summary_metadata_peak_bytes']=peak;state['summary_stop_reason']=stop;save()
    h.need(job['all_processes_closed'] is True,'local_batch_summary_closure_unknown')
    if (analysis/'result.json').exists():
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=identity,
                maximum_bytes=p.META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=pointer_path,maximum_bytes=p.META,maximum_files=10000))
    h.need(stop is None and job['validity']=='valid' and job['execution']=='completed' and job['returncode']==0,
        'local_batch_summary_failed_without_native_replay')
    ptr=h.verified_pointer(c.data,pointer_path,c.seal,False);check_summary(h.read(h.member(c.data,ptr['attempt_relative'])/'result.json'),c,state['cases'])
    return {'path':str(pointer_path),**record(pointer_path)}


def run(a,c,output):
    seal_path=c.data/'Seals'/output.name/'pointer.archive.json'
    if seal_path.exists():
        h.need(a.resume,'local_batch_already_sealed')
        pointer=h.verified_pointer(c.data,seal_path,c.seal,False);old=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(old.get('root_commit')==a.root_commit and old.get('evaluation_matrix_complete') is True and
            len(old['cases'])==50 and {v['case_id'] for v in old['cases']}==p.ids(c.source),'local_batch_sealed_matrix_scope')
        cases=[complete(c,key,a.root_commit) for key in ordered(p.ids(c.source))]
        h.need(all(v is not None for v in cases),'local_batch_sealed_case_missing')
        summary=Path(old['summary_pointer']['path']);h.need(record(summary)=={k:old['summary_pointer'][k] for k in ('bytes','sha256')},'local_batch_sealed_summary_changed')
        ptr=h.verified_pointer(c.data,summary,c.seal,False);check_summary(h.read(h.member(c.data,ptr['attempt_relative'])/'result.json'),c,cases)
        return 0
    state={'kind':'axone_all_span_local_evaluation_matrix','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'evaluation_matrix_complete':False,'scientific_matrix_complete':False,'new_training':False,'cases':[],'finished':False,
        'metadata_reservation_automatically_released':False,'metadata_guard_between_cases_is_atomic':False,'summary_number':a.summary_number}
    if a.resume:
        old=h.read(output/'result.json');h.need(old['kind']==state['kind'] and old['root_commit']==a.root_commit,'local_batch_resume_identity')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        with (output/('resume-'+stamp+'-previous-result.json')).open('xb') as f:f.write(e.encoded(old))
        state['metadata_ticket']=old['metadata_ticket'];ticket=Path(state['metadata_ticket']['path'])
        h.need(record(ticket)=={k:state['metadata_ticket'][k] for k in ('bytes','sha256')},'local_batch_resume_ticket_changed')
        c.pool.admit(ticket,case_id='local_p6_matrix_metadata',root_commit=a.root_commit,storage_id=h.ARCHIVE,minimum_bytes=p.META)
    else:
        guard(c,output)
        with c.pool.transaction() as db:q=c.pool.quantities(db)
        h.need(q['capacity_bytes']-q['committed_bytes']-q['reserved_bytes']>=p.META,'local_batch_metadata_capacity')
        ticket=c.pool.reserve('local-p6-matrix-'+a.root_commit[:8]+'-metadata','local_p6_matrix_metadata',a.root_commit,p.META,str(uuid.uuid4()))
        state['metadata_ticket']={'path':str(ticket),**record(ticket)}
    def save():(output/'result.json').write_bytes(e.encoded(state))
    save()
    try:
        for key in ordered(p.ids(c.source)):
            guard(c,output);value=complete(c,key,a.root_commit)
            if value is None:
                args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_all_span_local_evaluation_pipeline.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime),'--cache',str(a.cache),
                    '--root-commit',a.root_commit,'--condition-id',key]
                stem='case-'+str(len(state['cases'])).zfill(3)
                with (output/(stem+'.stdout.log')).open('ab') as stdout,(output/(stem+'.stderr.log')).open('ab') as stderr:
                    child=subprocess.Popen(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000);api=_Windows()
                    try:identity=api.identity(child._handle)
                    except OSError:identity={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_query':True}
                    state['active_python_supervisor']={'case_id':key,'pid':child.pid,'identity':identity,'native_closure_attested_by_this_record':False};save()
                    code=child.wait()
                state['active_python_supervisor']['returncode']=code;save();guard(c,output)
                h.need(code==0,'local_batch_case_stopped_without_automatic_native_retry')
                value=complete(c,key,a.root_commit);h.need(value is not None,'local_batch_case_without_independent_audit')
            state['cases'].append(value);state.pop('active_python_supervisor',None);save()
        h.need(len(state['cases'])==50 and {v['case_id'] for v in state['cases']}==p.ids(c.source),'local_batch_all_fifty_outcomes')
        state['summary_pointer']=summarize(a,c,output,state,save)
        state.update(evaluation_matrix_complete=True,analysis_complete=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;state['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    if state['analysis_complete']:
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,maximum_bytes=p.META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=seal_path,maximum_bytes=p.META,maximum_files=10000))
    return 0 if state['analysis_complete'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','runtime','cache','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--root-commit',required=True);parser.add_argument('--resume',action='store_true')
    parser.add_argument('--summary-number',type=int,default=1);a=parser.parse_args()
    h.need(1<=a.summary_number<=99 and (a.resume or a.summary_number==1),'local_batch_summary_attempt_number')
    a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
    h.need(a.runtime.is_dir() and a.cache.is_file(),'local_batch_runtime_and_cache')
    c=p.context(SimpleNamespace(**vars(a),condition_id='span25_uniform_managed'));output=a.output.resolve()
    h.need(output.is_relative_to(c.data/'Experiments') and (a.resume or not output.exists()),'local_batch_owned_output')
    output.mkdir(parents=True,exist_ok=a.resume)
    with p.exclusive_dispatch(p.CONTROL/('local-p6-matrix-'+a.root_commit+'.lock')):return run(a,c,output)


if __name__=='__main__':raise SystemExit(main())
