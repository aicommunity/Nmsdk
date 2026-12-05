"""Run all fifty growth cases; resume only from actual closed archived work."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_arbor_growth_case as d

r=d.r;h=d.h
KIND='axone_trained_arbor_growth_matrix_slice'
PATHS=('source_root','data_root','runtime','cache')
COUNTS=dict(windows=36,samples=1080036,receiver_windows=287,receiver_samples=8610287)


def need(value,reason):
    if not value:raise ValueError('growth_matrix_'+reason)


def whole_index(index):
    ids=sorted(r.design.transfer.ids())
    need(len(ids)==50 and index.get('runtime_execution_allowed') is True and index.get('protocol_id')==r.PROTOCOL and
        type(index.get('configurations')) is dict and sorted(index['configurations'])==ids and
        sorted(index.get('bound_condition_ids',[]))==ids,'whole_fifty_bound_cases')
    return ids


def complete_matrix(ids,accepted):
    need(ids==sorted(r.design.transfer.ids()) and len(ids)==50,'whole_summary_scope')
    need(set(accepted)<=set(ids),'unknown_summary_case')
    for case,row in accepted.items():
        need(row.get('case_id')==case and row.get('raw_readback_verified') is True and
            row.get('native_replayed') is False and all(type(row.get(k)) is int and row[k]==v for k,v in COUNTS.items()),
            'complete_case_counts_and_raw_evidence')
    return len(accepted)==50


def closed_owner(folder,entry,args,memory,processes,wall,success=True):
    """Closed kernel identity, applied limits and exact executable input bytes."""
    owner,request,result,before,after=[h.read(folder/name) for name in
        ('owned-process.json','request.json','result.json','limits-before-exec.json','limits-after.json')]
    need(result.get('kind')=='axone_windows_owned_worker_result' and result.get('schema_version')==1 and
        result.get('all_processes_closed') is True and result.get('child_resumed') is True and result.get('validity')=='valid' and
        result['job_name']==owner['job_name']==request['job_name'] and result['job_name'].startswith('Local\\AxoneWorker-') and
        result['process_times']['creation_filetime']==owner['creation_filetime'] and
        int(result['process_times']['exit_filetime'])>int(owner['creation_filetime']) and
        owner.get('suspended_until_limits_applied') is True and owner.get('pid',0)>0 and
        request['entry']==dict(path=str(entry),size=entry.stat().st_size,sha256=h.sha(entry.read_bytes())) and
        request['memory_bytes']==memory and request['maximum_processes']==processes and
        request['maximum_wall_seconds']==wall and request['arguments']==args and
        request['working_directory']==str(folder) and request['python']['path']==owner['executable'], 'actual_closed_owner')
    for limits in (before,after):
        need(limits.get('flags')==0x2208 and limits.get('memory_bytes')==memory and
            limits.get('maximum_processes')==processes,'actual_applied_owner_limits')
    if success:need(result.get('execution')=='completed' and result.get('returncode')==0 and
        result.get('descendants_terminated') is False,'successful_natural_owner_closure')
    return result


def names(x,number):
    base=d.attempt(x.key)
    return base,base+f'-pipeline-{number:02d}',base+f'-analysis-{number:02d}'


def pipeline(x,root,number):
    base,name,analysis=names(x,number);path=x.data/'Seals'/name/'pointer.archive.json'
    pointer=h.verified_pointer(x.data,path,x.seal,False)
    need(pointer['attempt_relative']=='Experiments/'+name,'sealed_pipeline_scope')
    folder=h.member(x.data,pointer['attempt_relative']);request_path=folder/'request.json';request=h.read(request_path)
    a=request['arguments']
    need(request.get('kind')=='axone_growth_dispatch_request' and request.get('schema_version')==1 and
        a['root_commit']==root and a['condition_id']==x.config['id'] and a['analysis_number']==number and
        a['source_root']==str(x.source) and a['data_root']==str(x.data) and a['analysis_only'] is (number!=1),
        'original_pipeline_request')
    argv=['--worker-request',str(request_path),'--request-sha256',d.record(request_path)['sha256']]
    closed_owner(folder/'pipeline-owner',x.source/r.SCRIPTS/'run_arbor_growth_case.py',argv,10*d.GIB,32,36000,False)
    return folder,request


def native_context(x,root):
    base,_,_=names(x,1);path=x.data/'Seals'/base/'pointer.archive.json'
    pointer=h.verified_pointer(x.data,path,x.seal,True)
    need(pointer['attempt_relative']=='NativeChecks/'+base,'sealed_native_scope')
    d.existing(r.CLAIMS,x.key,x.identity,root)
    folder,request=pipeline(x,root,1);gate=h.member(x.data,pointer['attempt_relative'])
    need(h.read(gate/'result.json')['selected_test_id']==r.TEST_PREFIX+x.config['id'] and
        h.read(gate/'runtime.json')['source_closure']['root']['head']==root,'native_actual_case_and_root')
    a=request['arguments'];limits=x.config['execution_limits']
    argv=['--source-root',str(x.source),'--data-root',str(x.data),'--runtime',a['runtime'],'--cache',a['cache'],
        '--protocol',str(x.source/(r.BASE+'protocols/'+r.PROTOCOL+'.json')),'--archive-id',h.ARCHIVE,
        '--expected-root-commit',root,'--partition','all','--case-id',r.TEST_PREFIX+x.config['id'],
        '--main-condition',str(x.source/x.config_ref['workspace_path']),'--output',str(gate),
        '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
        '--capacity-reservation',request['tickets'][base]]
    closed_owner(folder/'native-owner',x.source/r.SCRIPTS/'Run-Server15NativeGate.py',argv,9*d.GIB,16,18000)
    return path,pointer


def comparable(value):return {k:v for k,v in value.items() if k!='reader_dependencies'}


def reader_evidence(x,root,native_path,native,number):
    _,_,name=names(x,number);path=x.data/'Seals'/name/'pointer.archive.json'
    pointer=h.verified_pointer(x.data,path,x.seal,False)
    need(pointer['attempt_relative']=='Experiments/'+name,'sealed_reader_scope')
    output=h.member(x.data,pointer['attempt_relative']);proof=h.read(output/'result.json')
    d.reader_result(proof,x.config['id'],root,native);folder,request=pipeline(x,root,number)
    if number!=1:need(request['arguments']['native_pointer']==str(native_path),'recovery_original_native_pointer')
    adapter=x.source/r.SCRIPTS/'Seal-Server15Attempt.py'
    argv=['--data-root',str(x.data),'--native-pointer',str(native_path),'--archive-adapter',str(adapter),
        '--archive-adapter-sha256',d.record(adapter)['sha256'],'--output',str(output)]
    closed=closed_owner(folder/'reader-owner',x.source/r.SCRIPTS/'analyze_arbor_growth.py',argv,8*d.GIB,16,14400)
    reader=h.load('growth_matrix_raw_reader',x.source/r.SCRIPTS/'analyze_arbor_growth.py')
    fresh=reader.readback(x.data,native_path,x.seal)
    need(comparable(fresh)==comparable(proof),'raw_readback_changed')
    need(h.verified_pointer(x.data,path,x.seal,False)==pointer,'reader_changed_during_readback')
    return dict(case_id=x.config['id'],analysis_pointer=dict(path=str(path),**d.record(path)),
        analysis_manifest_sha256=pointer['manifest']['sha256'],reader_job=closed,raw_readback_verified=True,native_replayed=False,**COUNTS)


def disposition(x,root):
    base,_,_=names(x,1);path=x.data/'Seals'/base/'pointer.archive.json'
    if path.exists():
        native_path,native=native_context(x,root);errors=[]
        for number in range(1,100):
            _,_,name=names(x,number)
            if not (x.data/'Seals'/name/'pointer.archive.json').exists():continue
            try:proof=reader_evidence(x,root,native_path,native,number)
            except Exception as error:errors.append(dict(number=number,error=str(error)))
            else:return dict(action='reuse',proof=proof,errors=errors)
        return dict(action='reader_only',native_path=native_path,errors=errors)
    paths=[x.data/'NativeChecks'/base,x.data/'Seals'/base,r.CLAIMS/x.key]
    paths+=list((x.data/'Experiments').glob(base+'-*'))+list((x.data/'Seals').glob(base+'-*'))
    need(not any(p.exists() for p in paths),'partial_or_claimed_native_no_automatic_replay')
    return dict(action='fresh',errors=[])


def arguments(value):
    a=SimpleNamespace(**value)
    for k in PATHS:setattr(a,k,Path(getattr(a,k)))
    return a


def case_arguments(a,case):
    return SimpleNamespace(**{k:getattr(a,k) for k in (*PATHS,'root_commit')},condition_id=case,
        native_pointer=None,analysis_only=False,analysis_number=1,worker_request=None,request_sha256=None)


def worker(a):
    raw=a.worker_request.read_bytes();need(h.sha(raw)==a.request_sha256,'immutable_matrix_request')
    request=json.loads(raw);need(request.get('kind')=='axone_growth_matrix_request' and request.get('schema_version')==1,'matrix_request_kind')
    args=arguments(request['arguments']);first=sorted(r.design.transfer.ids())[0];x=d.context(case_arguments(args,first))
    out=Path(request['output']);need(a.worker_request.resolve(strict=True)==out/'request.json','matrix_request_location')
    ids=whole_index(h.read(x.source/(r.design.RUNTIME+'conditions.json')))
    result=dict(kind=KIND,schema_version=1,analysis_complete=False,growth_matrix_complete=False,
        P8_complete=False,whole_plan_complete=False,finished=False,root_commit=args.root_commit,
        declared_cases=50,declared_windows=1800,accepted_cases={},new_native_cases=[],reader_only_cases=[])
    try:
        for case in ids:
            if request['deadline_unix']-time.time()<39600:
                result['stop_reason']='bounded_slice_closed_resume_from_archives';break
            ca=case_arguments(args,case);current=d.context(ca);previous=disposition(current,args.root_commit)
            if previous['action']=='fresh':
                d.execute(ca);result['new_native_cases'].append(case);previous=disposition(current,args.root_commit)
            if previous['action']=='reader_only':
                ca.analysis_only=True;ca.analysis_number=args.recovery_number;ca.native_pointer=previous['native_path']
                d.execute(ca);result['reader_only_cases'].append(case);previous=disposition(current,args.root_commit)
            need(previous['action']=='reuse','case_has_no_accepted_reader')
            result['accepted_cases'][case]=previous['proof'];complete_matrix(ids,result['accepted_cases'])
            (out/'progress.json').write_bytes(d.encoded(dict(accepted_cases=len(result['accepted_cases']),last_case=case,
                growth_matrix_complete=False,P8_complete=False,whole_plan_complete=False)))
        complete=complete_matrix(ids,result['accepted_cases'])
        result.update(analysis_complete=complete,growth_matrix_complete=complete,
            totals={k:sum(v[k] for v in result['accepted_cases'].values()) for k in COUNTS})
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;(out/'worker-result.json').write_bytes(d.encoded(result))
    return 0 if result['analysis_complete'] or result.get('stop_reason')=='bounded_slice_closed_resume_from_archives' else 1


def run(a):
    need(type(a.slice_number) is int and 1<=a.slice_number<=99 and type(a.recovery_number) is int and
        2<=a.recovery_number<=99,'explicit_slice_and_recovery_numbers')
    first=sorted(r.design.transfer.ids())[0];x=d.context(case_arguments(a,first));d.require_idle()
    need((x.source/r.SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes(),'published_matrix_entry')
    whole_index(h.read(x.source/(r.design.RUNTIME+'conditions.json')))
    name='agm-'+a.root_commit[:8]+f'-s{a.slice_number:02d}';out=x.data/'Experiments'/name
    need(not out.exists() and not (x.data/'Seals'/name).exists(),'fresh_matrix_slice')
    ticket_path=x.pool.reserve(case_id='p8_growth_matrix_slice',root_commit=a.root_commit,attempt_id=name,
        amount=d.META,owner_nonce=str(uuid.uuid4()),purpose='analysis')
    out.mkdir();request=dict(kind='axone_growth_matrix_request',schema_version=1,
        arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},output=str(out),deadline_unix=time.time()+604000)
    path=out/'request.json';path.write_bytes(d.encoded(request))
    owned=d.supervise(Path(__file__),['--worker-request',str(path),'--request-sha256',d.record(path)['sha256']],
        out/'matrix-owner',x,[out],12*d.GIB,604800,32)
    value=h.read(out/'worker-result.json') if (out/'worker-result.json').is_file() else {}
    complete=value.get('growth_matrix_complete') is True and owned['worker']['returncode']==0 and owned['stop_reason'] is None
    value.update(kind=KIND,schema_version=1,analysis_complete=complete,growth_matrix_complete=complete,
        P8_complete=False,whole_plan_complete=False,owned_matrix=owned)
    (out/'result.json').write_bytes(d.encoded(value));_,pointer=d.seal_output(x,out,'analysis')
    settled=x.pool.commit_analysis_closed(h.read(ticket_path)['token'],pointer,owned['worker'])
    need(not settled['exceeded_reservation'] and not settled['over_capacity'],'matrix_quantity_exceeded')
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in (*[k.replace('_','-') for k in PATHS],'worker-request'):p.add_argument('--'+k,type=Path)
    p.add_argument('--root-commit');p.add_argument('--request-sha256')
    p.add_argument('--slice-number',type=int,default=1);p.add_argument('--recovery-number',type=int,default=2)
    a=p.parse_args();sys.dont_write_bytecode=True
    os.environ['PATH']=str(Path(r.t.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    if a.worker_request is not None:return worker(a)
    need(all(getattr(a,k) is not None for k in (*PATHS,'root_commit')),'complete_arguments')
    with d.exclusive_dispatch(r.CONTROL/'local-evaluation-admission-worker.lock'):result=run(a)
    print(json.dumps({k:result.get(k) for k in ('growth_matrix_complete','P8_complete','error')}))
    return 0 if result['growth_matrix_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
