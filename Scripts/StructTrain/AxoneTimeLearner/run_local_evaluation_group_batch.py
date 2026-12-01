"""Fifty P6 local evaluations in five groups of ten, followed by independent audits."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_all_span_local_evaluation_pipeline as p
import run_all_span_local_evaluation_batch as serial
from Scripts.StructTrain.AxoneTimeLearner import local_evaluation_group_state as native_group
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times

e=p.e;h=p.h;record=serial.record;KIND='axone_local_evaluation_group_matrix_dispatch'


def partitions():return [(span,native_group.members(span)) for span in e.SPANS]


def run_child(command,stem,c,output,state,save):
    serial.guard(c,output)
    with (output/(stem+'.stdout.log')).open('ab') as stdout,(output/(stem+'.stderr.log')).open('ab') as stderr:
        child=subprocess.Popen(command,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
        api=_Windows()
        try:identity=api.identity(child._handle)
        except OSError:identity={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_query':True}
        state['current_supervisor']={'pid':child.pid,'identity':identity,'stage':stem,
            'scope':'retained Python handle; native closure requires owned Job evidence'};save()
        while child.poll() is None:
            if p.tree_bytes([output])>=p.META-p.MARGIN:
                child.terminate();child.wait();raise RuntimeError('local_group_batch_metadata_threshold')
            time.sleep(.25)
        code=child.wait()
    state['current_supervisor']['returncode']=code;save();serial.guard(c,output)
    h.need(code==0,'local_group_batch_child_failed_without_retry:'+stem)
    state['current_supervisor']=None;save()


def verify_groups(c,root,groups):
    h.need(len(groups)==5 and {v['span_ms'] for v in groups}==set(e.SPANS),'local_group_batch_all_five_groups')
    for row in groups:
        ref=row['group_pointer'];path=Path(ref['path']).resolve(strict=True)
        h.need({'path':str(path),**record(path)}==ref,'local_group_batch_group_pointer_changed')
        actual=native_group.verify(c.data,path,c.seal,root,c.source)
        h.need(actual==row,'local_group_batch_group_evidence_changed')


def run(a,c,output):
    accepted=c.data/'Seals'/output.name/'pointer.archive.json'
    if accepted.exists():
        h.need(a.resume,'local_group_batch_already_sealed')
        ptr=h.verified_pointer(c.data,accepted,c.seal,False);old=h.read(h.member(c.data,ptr['attempt_relative'])/'result.json')
        h.need(old.get('kind')==KIND and old.get('root_commit')==a.root_commit and old.get('evaluation_matrix_complete') is True and
            old.get('target_native_parallelism')==10 and old.get('reader_parallelism')==1 and len(old['cases'])==50 and
            {v['case_id'] for v in old['cases']}==p.ids(c.source),'local_group_batch_sealed_scope')
        verify_groups(c,a.root_commit,old['native_groups'])
        cases=[serial.complete(c,key,a.root_commit) for key in serial.ordered(p.ids(c.source))]
        h.need(all(v is not None for v in cases),'local_group_batch_sealed_case_missing')
        ref=old['summary_pointer'];summary=Path(ref['path']);h.need(record(summary)=={k:ref[k] for k in ('bytes','sha256')},'local_group_batch_summary_pointer_changed')
        sp=h.verified_pointer(c.data,summary,c.seal,False);serial.check_summary(h.read(h.member(c.data,sp['attempt_relative'])/'result.json'),c,cases)
        return 0
    state={'kind':KIND,'schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,'new_training':False,
        'evaluation_matrix_complete':False,'scientific_matrix_complete':False,'cases':[],'native_groups':[],
        'finished':False,'native_groups_started_this_invocation':0,'reader_parallelism':1,'target_native_parallelism':10,
        'metadata_reservation_automatically_released':False,'summary_number':a.summary_number}
    if a.resume:
        old=h.read(output/'result.json');h.need(old['kind']==KIND and old['root_commit']==a.root_commit,'local_group_batch_resume_scope')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        with (output/('resume-'+stamp+'-previous-result.json')).open('xb') as f:f.write(e.encoded(old))
        state['metadata_ticket']=old['metadata_ticket'];ticket=Path(state['metadata_ticket']['path'])
        h.need(record(ticket)=={k:state['metadata_ticket'][k] for k in ('bytes','sha256')},'local_group_batch_metadata_ticket_changed')
        c.pool.admit(ticket,case_id='local_p6_group_matrix',root_commit=a.root_commit,storage_id=h.ARCHIVE,minimum_bytes=p.META,purpose='analysis')
    else:
        serial.guard(c,output)
        ticket=c.pool.reserve('local-p6-group-matrix-'+a.root_commit[:8]+'-metadata','local_p6_group_matrix',a.root_commit,
            p.META,str(uuid.uuid4()),purpose='analysis')
        state['metadata_ticket']={'path':str(ticket),**record(ticket)}
    def save():(output/'result.json').write_bytes(e.encoded(state))
    save()
    try:
        for span,ids in partitions():
            state['span_ms']=span;save();serial.guard(c,output)
            identity='local-p6-native-'+a.root_commit[:8]+'-span'+str(span)+'-01'
            native_out=c.data/'Experiments'/identity;pointer=c.data/'Seals'/identity/'pointer.archive.json'
            if not pointer.exists():
                h.need(not native_out.exists(),'local_group_batch_partial_group_requires_recovery')
                command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_local_evaluation_native_group.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime),'--cache',str(a.cache),
                    '--root-commit',a.root_commit,'--output',str(native_out),'--condition-ids',*ids]
                state['native_groups_started_this_invocation']+=1;save()
                run_child(command,'native-span'+str(span),c,output,state,save)
            group=native_group.verify(c.data,pointer,c.seal,a.root_commit,c.source)
            h.need(group['span_ms']==span and set(h.read(native_out/'result.json')['cases'])==set(ids),'local_group_batch_changed_members')
            state['native_groups'].append(group);save()
            for selected in ids:
                attempt=serial.attempt(c.index,a.root_commit,selected);previous=c.data/'Experiments'/('pipeline-'+attempt)
                value=serial.complete(c,selected,a.root_commit) if previous.exists() else None
                if value is None:
                    command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_all_span_local_evaluation_pipeline.py')),
                        '--source-root',str(c.source),'--data-root',str(c.data),'--root-commit',a.root_commit,'--condition-id',selected,
                        '--native-preexecuted','--native-group-pointer',str(pointer)]
                    run_child(command,'reader-'+f'{len(state["cases"]):03d}',c,output,state,save)
                    value=serial.complete(c,selected,a.root_commit);h.need(value is not None,'local_group_batch_independent_analysis_missing')
                state['cases'].append(value);save()
        verify_groups(c,a.root_commit,state['native_groups'])
        h.need(len(state['cases'])==50 and {v['case_id'] for v in state['cases']}==p.ids(c.source),'local_group_batch_all_fifty_outcomes')
        with p.exclusive_dispatch(p.CONTROL/'local-evaluation-admission-worker.lock'):
            h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'local_group_batch_summary_unresolved_group')
            state['summary_pointer']=serial.summarize(a,c,output,state,save)
        state.update(analysis_complete=True,evaluation_matrix_complete=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;state['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    if state['analysis_complete']:
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,maximum_bytes=p.META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=accepted,maximum_bytes=p.META,maximum_files=10000))
    print(json.dumps({k:state.get(k) for k in ('analysis_complete','evaluation_matrix_complete','span_ms','error')}))
    return 0 if state['analysis_complete'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','runtime','cache','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--root-commit',required=True);parser.add_argument('--resume',action='store_true')
    parser.add_argument('--summary-number',type=int,default=1);a=parser.parse_args()
    h.need(type(a.summary_number) is int and 1<=a.summary_number<=99 and (a.resume or a.summary_number==1),'local_group_batch_summary_attempt_number')
    a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
    h.need(a.runtime.is_dir() and a.cache.is_file(),'local_group_batch_runtime_and_cache')
    c=p.context(SimpleNamespace(**vars(a),condition_id='span25_uniform_managed'));output=a.output.resolve()
    h.need(output.is_relative_to(c.data/'Experiments') and (a.resume or not output.exists()),'local_group_batch_owned_output')
    output.mkdir(parents=True,exist_ok=a.resume)
    with p.exclusive_dispatch(p.CONTROL/('local-p6-matrix-'+a.root_commit+'.lock')):return run(a,c,output)
if __name__=='__main__':raise SystemExit(main())
