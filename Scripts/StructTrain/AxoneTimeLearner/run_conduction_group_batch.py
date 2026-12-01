"""All 468 P1 conditions: 46 groups of ten and one of eight, with separate readers."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner import conduction_matrix as m
from Scripts.StructTrain.AxoneTimeLearner.run_conduction_native_group import group_identity
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import write,record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times


def run_child(command,stem,c,output,state,save,wall):
    x.h.need(x.tree_bytes([output])<x.META-x.MARGIN,'conduction_matrix_metadata_preflight')
    deadline=time.monotonic()+wall
    with (output/(stem+'.stdout.log')).open('xb') as stdout,(output/(stem+'.stderr.log')).open('xb') as stderr:
        child=subprocess.Popen(command,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
        api=_Windows()
        try:identity=api.identity(child._handle)
        except OSError:identity={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_identity_query':True}
        state['current_supervisor']=dict(pid=child.pid,identity=identity,stage=stem,
            scope='retained Python supervisor handle; native and reader closure have separate evidence');save()
        try:
            while child.poll() is None:
                x.h.need(x.tree_bytes([output])<x.META-x.MARGIN,'conduction_matrix_metadata_threshold')
                x.h.need(time.monotonic()<deadline,'conduction_matrix_supervisor_timeout_no_automatic_retry')
                time.sleep(.25)
            return child.wait()
        finally:
            if child.poll() is None:child.terminate();child.wait()
            state['current_supervisor']=None;save()


def verified_reader(c,selected,pointer,group_pointer,root):
    h=x.h
    with redirect_stdout(io.StringIO()):
        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=pointer,
            maximum_bytes=x.META,maximum_files=10000))
    ptr=h.read(pointer);state=h.read(h.member(c.data,ptr['attempt_relative'])/'result.json')
    m.checked_pipeline(state,selected,root,h.sha((c.source/(h.SCRIPTS+'run_conduction_reader.py')).read_bytes()))
    h.need(ptr['status']['role']=='analysis' and ptr['status']['analysis_complete']==state['analysis_complete'] and
        state['native_group_pointer']==record(group_pointer),'conduction_matrix_reader_archive_binding')
    if not state['analysis_complete']:return state,None
    ref=state['analysis_pointer'];ap=Path(ref['path'])
    h.need(record(ap)==ref,'conduction_matrix_reader_pointer_changed')
    analysis=h.verified_pointer(c.data,ap,c.seal,False)
    result=h.read(h.member(c.data,analysis['attempt_relative'])/'result.json')
    native=x.verified_native(c,c.data/'Seals'/c.attempt/'pointer.archive.json',root)
    h.need(state['native_pointer']==record(native['pointer_path']) and result['group_pointer']==record(group_pointer),
             'conduction_matrix_reader_native_or_group_changed')
    row=m.checked_row(result,c.original,root,native['pointer']['manifest']['sha256'],
        h.sha((c.source/(h.SCRIPTS+'Analyze-Server15ConductionEnvelope.py')).read_bytes()))
    return state,row


def previous(c,a):
    if a.resume_from is None:return {}
    with redirect_stdout(io.StringIO()):
        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=x.h.ARCHIVE,verify_pointer=a.resume_from,
            maximum_bytes=x.META,maximum_files=1000000))
    ptr=x.h.read(a.resume_from);old=x.h.read(x.h.member(c.data,ptr['attempt_relative'])/'result.json')
    x.h.need(ptr['status']['role']=='analysis' and old.get('kind')==m.BATCH and old.get('root_commit')==a.root_commit and
        old.get('finished') is True and old.get('current_supervisor') is None,'conduction_matrix_resume_terminal_scope')
    return old


def run(a,c,output):
    h=x.h;old=previous(c,a);resume=bool(old)
    state=dict(kind=m.BATCH,schema_version=1,root_commit=a.root_commit,analysis_complete=False,
        conduction_matrix_complete=False,scientific_matrix_complete=False,full_P1_accepted=False,
        finished=False,current_supervisor=None,cases={},native_groups=[],target_native_parallelism=10,reader_parallelism=1,
        producer_sha256=h.sha(Path(__file__).read_bytes()),metadata_reservation_automatically_released=False,
        native_groups_started_this_invocation=0,learning_performed=False,classification_evaluated=False,
        resume_from=record(a.resume_from) if resume else None)
    def save():write(output/'result.json',state,replace=True)
    save();rows=[]
    try:
        ticket=c.pool.reserve(output.name+'-meta','p1_conduction_matrix_metadata',a.root_commit,x.META,str(uuid.uuid4()),purpose='analysis')
        state['metadata_ticket']=record(ticket);save()
        source_cases={v['id']:v for v in x.r.e.cases(c.source)}
        for ordinal,ids in enumerate(m.partitions(source_cases)):
            name=group_identity(a.root_commit,ids,c.recipe)+'-01'
            folder=c.data/'Experiments'/name;gp=c.data/'Seals'/name/'pointer.archive.json'
            state['group_ordinal']=ordinal;save()
            if not gp.exists():
                h.need(not folder.exists(),'conduction_matrix_partial_primary_group_requires_recovery')
                command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_conduction_native_group.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime),'--cache',str(a.cache),
                    '--root-commit',a.root_commit,'--output',str(folder),'--condition-ids',*ids]
                state['native_groups_started_this_invocation']+=1;save()
                code=run_child(command,'native-'+f'{ordinal:02d}',c,output,state,save,5400)
                h.need(code==0,'conduction_matrix_native_group_failed_no_automatic_retry')
            else:h.need(resume,'conduction_matrix_existing_group_requires_explicit_resume')
            group=x.verify_group(c,gp,a.root_commit)
            h.need(set(group['cases'])==set(ids),'conduction_matrix_group_members_changed')
            state['native_groups'].append(record(gp));save()
            for selected in ids:
                original=source_cases[selected];gr=group['cases'][selected]
                item=dict(condition_id=selected,native_group_pointer=record(gp),capture_valid=False)
                if gr.get('native_checks_passed') is not True:
                    row=m.failed_row(original,'native',gr.get('error','Native capture did not meet the declared checks.'))
                    item.update(failure_stage='native',native_case_record=gr)
                else:
                    cc=x.context(SimpleNamespace(**vars(a),condition_id=selected));x.claim(cc,a.root_commit)
                    x.verify_group(cc,gp,a.root_commit,case_id=selected)
                    first=c.data/'Seals'/('pipeline-'+cc.attempt+'-reader-01')/'pointer.archive.json'
                    number=a.reader_analysis_number;target=c.data/'Seals'/('pipeline-'+cc.attempt+f'-reader-{number:02d}')/'pointer.archive.json'
                    chosen=None;reader=None;row=None
                    if first.exists():
                        h.need(resume,'conduction_matrix_existing_reader_requires_explicit_resume')
                        reader,row=verified_reader(cc,selected,first,gp,a.root_commit);chosen=first
                    if row is None and (chosen is None or number>=2):
                        if target.exists():
                            h.need(resume,'conduction_matrix_existing_reader_requires_explicit_resume')
                        else:
                            command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_conduction_reader.py')),
                                '--source-root',str(c.source),'--data-root',str(c.data),'--root-commit',a.root_commit,
                                '--condition-id',selected,'--native-group-pointer',str(gp),'--analysis-number',str(number)]
                            if number>=2:command+=['--analysis-only']
                            code=run_child(command,'reader-'+f'{len(state["cases"]):03d}',c,output,state,save,3600)
                            h.need(target.is_file(),'conduction_matrix_reader_has_no_closed_archive:'+str(code))
                        reader,row=verified_reader(cc,selected,target,gp,a.root_commit);chosen=target
                    item['reader_pipeline_pointer']=record(chosen)
                    if row is None:
                        row=m.failed_row(original,'reader',reader.get('error','Independent reader did not complete.'))
                        item['failure_stage']='reader'
                    else:item.update(capture_valid=True,analysis_pointer=reader['analysis_pointer'])
                rows.append(row);state['cases'][selected]=item;save()
        summary=m.summarize(list(source_cases.values()),rows)
        h.need(len(state['native_groups'])==47,'conduction_matrix_all_declared_groups_required')
        state.update(analysis_complete=True,conduction_matrix_complete=summary['conduction_matrix_complete'],summary=summary,rows=rows)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save()
    with redirect_stdout(io.StringIO()):
        c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
            maximum_bytes=x.META,maximum_files=1000000))
        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,
            verify_pointer=c.data/'Seals'/output.name/'pointer.archive.json',maximum_bytes=x.META,maximum_files=1000000))
    print(json.dumps({k:state.get(k) for k in ('analysis_complete','conduction_matrix_complete','error')}))
    return 0 if state['conduction_matrix_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','data-root','runtime','cache','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--resume-from',type=Path)
    p.add_argument('--reader-analysis-number',type=int,default=1);a=p.parse_args()
    h=x.h
    h.need(type(a.reader_analysis_number) is int and 1<=a.reader_analysis_number<=99 and
        (a.resume_from is not None or a.reader_analysis_number==1),'conduction_matrix_explicit_reader_retry_required')
    a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
    h.need(a.runtime.is_dir() and a.cache.is_file(),'conduction_matrix_runtime_and_cache')
    ids=sorted(v['id'] for v in x.r.e.cases(a.source_root))
    c=x.context(SimpleNamespace(**vars(a),condition_id=ids[0]));output=a.output.resolve()
    h.need(h.read(c.source/m.CONFIG)==m.configuration(c.source) and
        x.r.e.source_record(c.source,m.CONFIG) in c.recipe['source_records'],'conduction_matrix_registered_configuration')
    h.need(output.is_relative_to(c.data/'Experiments') and not output.exists() and
        re.fullmatch('p1oe-'+a.root_commit[:8]+'-matrix-[0-9]{2}',output.name) and
        not (c.data/'Seals'/output.name).exists(),'conduction_matrix_fresh_output')
    output.mkdir()
    with x.exclusive_dispatch(x.r.control.CONTROL/('conduction-matrix-'+a.root_commit+'.lock')):return run(a,c,output)
if __name__=='__main__':raise SystemExit(main())
