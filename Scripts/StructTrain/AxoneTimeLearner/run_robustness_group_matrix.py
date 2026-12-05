"""Resume the complete 1674-group P7 matrix from verified archived evidence."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import robustness_group_resume as resume

g = resume.group
h = g.h
KIND = 'axone_robustness_group_matrix_slice'
PATHS = ('source_root','data_root','runtime','cache','control_analysis_pointer','control_execution_pointer')


def need(value, reason):
    if not value:raise ValueError('P7_matrix_'+reason)


def whole_plan(index, load):
    need(index.get('kind') == 'axone_robustness_native_group_plan_index' and
         type(index.get('schema_version')) is int and index['schema_version'] == 1 and
         index.get('runtime_execution_allowed') is False and
         index.get('scope') == g.native.FULL and index.get('model_count') == 310 and
         index.get('source_task_count') == 16740 and index.get('group_count') == 1674 and
         type(index.get('groups')) is list and len(index['groups']) == 1674, 'whole_1674_group_index')
    cases = [];groups = []
    for ordinal,ref in enumerate(index['groups']):
        value = load(ref);selected = g.plan.pending(value)
        need(value['ordinal'] == ordinal, 'ordered_whole_group_plan')
        cases.extend(task['case_id'] for task in selected['declared_tasks']);groups.append(value)
    need(len(cases) == len(set(cases)) == 16740 and cases == sorted(cases), 'all_16740_unique_primary_cases')
    return groups


def complete_matrix(groups, accepted):
    need(len(groups) == 1674 and len({row['id'] for row in groups}) == 1674, 'whole_matrix_summary_scope')
    expected = {row['id']:{task['case_id'] for task in row['tasks']} for row in groups}
    need(set(accepted) <= set(expected), 'unknown_group_result')
    for name,value in accepted.items():
        need(set(value) == expected[name] and len(value) == 10 and
             all(row.get('raw_readback_verified') is True and row.get('native_replayed') is False
                 for row in value.values()), 'ten_verified_readers_per_group')
    return len(accepted) == 1674 and sum(len(value) for value in accepted.values()) == 16740


def arguments(value):
    result = SimpleNamespace(**value)
    for key in PATHS:setattr(result,key,Path(getattr(result,key)))
    return result


def encode(value):return g.admission.aggregate.c.b.encode(value)


def read_request(path, digest, kind):
    raw = path.read_bytes();need(h.sha(raw) == digest, 'immutable_owned_request')
    value = json.loads(raw)
    need(value.get('kind') == kind and value.get('schema_version') == 1, 'owned_request_kind')
    a = arguments(value['arguments']);x = g.context(a)
    need((x.source/h.SCRIPTS/Path(__file__).name).read_bytes() == Path(__file__).read_bytes(), 'published_matrix_entry')
    return value,a,x


def recover(a, x, number):
    s = resume.stage_context(x,a.root_commit);accepted,errors = resume.previous_readers(x,a.root_commit,s)
    if len(accepted) == 10:return accepted
    name,names = resume.recovery_names(s,number);out = x.data/'Experiments'/name
    need(not out.exists(), 'fresh_explicit_reader_recovery_number')
    handoff,_ = g.preflight(a,x)
    pending = [case for case in names if case not in accepted]
    rows = [dict(attempt_id=names[case],case_id=case+'_reader',root_commit=a.root_commit,amount=g.META,
        purpose='analysis',owner_nonce=str(uuid.uuid4())) for case in pending]
    rows.append(dict(attempt_id=name,case_id='p7_reader_recovery',root_commit=a.root_commit,amount=2*g.META,
        purpose='analysis',owner_nonce=str(uuid.uuid4())))
    for row in rows:
        need(not (x.data/'Experiments'/row['attempt_id']).exists() and
             not (x.data/'Seals'/row['attempt_id']).exists(), 'fresh_recovery_outputs')
    tickets = x.pool.reserve_many(rows);out.mkdir()
    request = dict(kind='axone_robustness_reader_recovery_request',schema_version=1,
        arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},number=number,
        pending_cases=pending,handoff=handoff,tickets={k:str(v) for k,v in tickets.items()},
        owner_nonces={row['attempt_id']:row['owner_nonce'] for row in rows})
    path = out/'request.json';path.write_bytes(encode(request))
    with g.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--reader-request',str(path),
            '--request-sha256',g.record(path)['sha256']],output=out/'recovery-owner',memory_bytes=3*g.GIB,
            maximum_processes=16,maximum_wall_seconds=40000) as job:
        closed,stop = g.monitor(job,out,x.data,handoff)
    g.verify_closed(closed)
    value = h.read(out/'worker-result.json') if (out/'worker-result.json').is_file() else {}
    complete = value.get('analysis_complete') is True and closed['returncode'] == 0 and stop is None
    value.update(kind=resume.KIND,schema_version=1,analysis_complete=complete,
        independent_group_audit_complete=complete,scientific_matrix_complete=False,
        owned_recovery_result=closed,stop_reason=stop,models_executed=False,native_replayed=False)
    (out/'result.json').write_bytes(encode(value));path,pointer = g.seal_attempt(x.seal,x.data,out,'analysis')
    ticket = h.read(tickets[name]);settled = x.pool.commit_analysis_closed(ticket['token'],pointer,closed)
    g.admission.aggregate.c.quantity_commit_valid(settled)
    need(complete, 'reader_recovery_failed_native_retained')
    # Do not trust the recovery's green result; verify the ten real readers.
    accepted,_ = resume.previous_readers(x,a.root_commit,s)
    need(len(accepted) == 10, 'recovery_requires_ten_real_readers')
    return accepted


def worker(a):
    request,args,x = read_request(a.worker_request,a.request_sha256,'axone_robustness_matrix_slice_request')
    out = Path(request['output']);need(a.worker_request.resolve(strict=True) == out/'request.json', 'slice_request_location')
    index = h.read(x.source/g.native.BASE/'window-group-plan-v1/index.json')
    groups = whole_plan(index,lambda ref:h.read(g.admission.checked_source_record(x.source,ref)))
    result = dict(kind=KIND,schema_version=1,root_commit=args.root_commit,analysis_complete=False,
        scientific_matrix_complete=False,P7_matrix_complete=False,whole_plan_complete=False,finished=False,
        declared_groups=1674,declared_cases=16740,accepted_groups={},new_native_groups=[],reader_recovery_groups=[])
    try:
        g.preflight(args,x)
        for value in groups:
            if request['deadline_unix']-time.time() < 216000+7200:
                result['stop_reason'] = 'bounded_slice_closed_resume_from_archives';break
            case_args = SimpleNamespace(**vars(args));case_args.group_ordinal = value['ordinal']
            current = g.context(case_args);previous = resume.disposition(current,args.root_commit)
            if previous['action'] == 'fresh':
                execution = g.run(case_args)
                result['new_native_groups'].append(value['id'])
                previous = resume.disposition(current,args.root_commit)
            if previous['action'] == 'readers_only':
                accepted = recover(case_args,current,args.recovery_number)
                result['reader_recovery_groups'].append(value['id'])
            else:
                need(previous['action'] == 'reuse', 'unknown_resume_action');accepted = previous['accepted']
            result['accepted_groups'][value['id']] = accepted
            complete_matrix(groups,result['accepted_groups'])
            (out/'progress.json').write_bytes(encode(dict(accepted_groups=len(result['accepted_groups']),
                accepted_cases=sum(len(v) for v in result['accepted_groups'].values()),last_group=value['id'],
                P7_matrix_complete=False,whole_plan_complete=False)))
        complete = complete_matrix(groups,result['accepted_groups'])
        result.update(analysis_complete=complete,scientific_matrix_complete=complete,P7_matrix_complete=complete)
    except Exception:result['error'] = traceback.format_exc()
    result['finished'] = True
    (out/'worker-result.json').write_bytes(encode(result))
    return 0 if result['analysis_complete'] or result.get('stop_reason') == 'bounded_slice_closed_resume_from_archives' else 1


def reader_worker(a):
    request,args,x = read_request(a.reader_request,a.request_sha256,'axone_robustness_reader_recovery_request')
    s = resume.stage_context(x,args.root_commit);name,_ = resume.recovery_names(s,request['number'])
    out = x.data/'Experiments'/name
    need(a.reader_request.resolve(strict=True) == out/'request.json', 'recovery_request_location')
    value = resume.recovery_worker(x,args.root_commit,request['number'],request,out)
    return 0 if value['analysis_complete'] else 1


def run(a):
    need(type(a.slice_number) is int and 1 <= a.slice_number <= 99 and
         type(a.recovery_number) is int and 2 <= a.recovery_number <= 99, 'explicit_slice_and_recovery_numbers')
    a.group_ordinal = 0;x = g.context(a)
    index = h.read(x.source/g.native.BASE/'window-group-plan-v1/index.json')
    whole_plan(index,lambda ref:h.read(g.admission.checked_source_record(x.source,ref)))
    handoff,_ = g.preflight(a,x)
    name = 'p7m-'+a.root_commit[:8]+f'-slice-{a.slice_number:02d}';out = x.data/'Experiments'/name
    need(not out.exists() and not (x.data/'Seals'/name).exists(), 'fresh_slice_namespace')
    ticket_path = x.pool.reserve(case_id='p7_matrix_slice',root_commit=a.root_commit,attempt_id=name,
        amount=2*g.META,owner_nonce=str(uuid.uuid4()),purpose='analysis')
    out.mkdir();request = dict(kind='axone_robustness_matrix_slice_request',schema_version=1,
        arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},output=str(out),
        deadline_unix=time.time()+604000)
    path = out/'request.json';path.write_bytes(encode(request))
    with g.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker-request',str(path),
            '--request-sha256',g.record(path)['sha256']],output=out/'matrix-owner',memory_bytes=24*g.GIB,
            maximum_processes=64,maximum_wall_seconds=604800) as job:
        closed,stop = g.monitor(job,out,x.data,handoff)
    g.verify_closed(closed)
    value = h.read(out/'worker-result.json') if (out/'worker-result.json').is_file() else {}
    complete = value.get('P7_matrix_complete') is True and closed['returncode'] == 0 and stop is None
    value.update(kind=KIND,schema_version=1,analysis_complete=complete,scientific_matrix_complete=complete,
        P7_matrix_complete=complete,whole_plan_complete=False,owned_matrix_result=closed,controller_stop_reason=stop)
    (out/'result.json').write_bytes(encode(value));path,pointer = g.seal_attempt(x.seal,x.data,out,'analysis')
    ticket = h.read(ticket_path);settled = x.pool.commit_analysis_closed(ticket['token'],pointer,closed)
    g.admission.aggregate.c.quantity_commit_valid(settled)
    return dict(P7_matrix_complete=complete,whole_plan_complete=False,execution_pointer=str(path),quantity_commit=settled)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in (*[k.replace('_','-') for k in PATHS],'worker-request','reader-request'):p.add_argument('--'+key,type=Path)
    p.add_argument('--root-commit');p.add_argument('--request-sha256')
    p.add_argument('--slice-number',type=int,default=1);p.add_argument('--recovery-number',type=int,default=2)
    a = p.parse_args();sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    os.environ['PATH'] = str(Path(g.admission.aggregate.c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    need(not (a.worker_request is not None and a.reader_request is not None), 'one_owned_role')
    if a.worker_request is not None:return worker(a)
    if a.reader_request is not None:return reader_worker(a)
    need(all(getattr(a,k) is not None for k in (*PATHS,'root_commit')), 'complete_matrix_arguments')
    with g.exclusive_dispatch(g.compute.CONTROL/'local-evaluation-admission-worker.lock'):result = run(a)
    print(json.dumps(result));return 0 if result['P7_matrix_complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
