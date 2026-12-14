"""Verify previous P7 work and recover readers without replaying Native."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_robustness_native_group as group
from main_capacity import record

h = group.h
KIND = 'axone_robustness_group_reader_recovery'


def need(value, reason):
    if not value:raise ValueError('P7_resume_'+reason)


def reader_module(source):
    return h.load('P7_resume_batch_reader',source/h.SCRIPTS/'Analyze-Server15RobustnessBatch.py')


def closed_coordinator(folder, stage, source):
    """A failed reader may close the coordinator unsuccessfully, but not live."""
    owner,request,result = [h.read(folder/name) for name in ('owned-process.json','request.json','result.json')]
    group.verify_closed(result)
    entry = source/h.SCRIPTS/'run_robustness_native_group.py'
    need(owner == h.read(stage/'coordinator-owned-process.json') and
         request == h.read(stage/'coordinator-request.json') and
         result.get('child_resumed') is True and
         result['job_name'] == owner['job_name'] == request['job_name'] and
         result['process_times']['creation_filetime'] == owner['creation_filetime'] and
         int(result['process_times']['exit_filetime']) > int(owner['creation_filetime']) and
         request['entry'] == dict(path=str(entry),size=entry.stat().st_size,sha256=h.sha(entry.read_bytes())) and
         request['memory_bytes'] == 22*group.GIB and request['maximum_processes'] == 64 and
         request['maximum_wall_seconds'] == 216000, 'actual_closed_original_coordinator')
    return result


def stage_context(x, root):
    ids = group.names(root,x.group)
    path = x.data/'Seals'/ids['stage']/'pointer.archive.json'
    pointer,folder,report,*_ = group.archived.native_stage(x.data,path,x.source,root,x.seal)
    need(set(report['cases']) == set(ids['cases']), 'whole_declared_native_group')
    pipeline = x.data/'Experiments'/ids['pipeline']
    closed_coordinator(pipeline/'controller-owner',folder,x.source)
    return dict(ids=ids,path=path,pointer=pointer,folder=folder,report=report,pipeline=pipeline)


def reader_arguments(x, native_path, stage_path, output):
    adapter = x.source/h.SCRIPTS/'Seal-Server15Attempt.py'
    return ['--data-root',str(x.data),'--gate-pointer',str(native_path),'--native-group-pointer',str(stage_path),
            '--archive-adapter',str(adapter),'--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(output)]


def comparable(value):
    return {k:v for k,v in value.items() if k != 'reader_dependencies'}


def reader_evidence(x, root, s, case, attempt, owner_folder):
    path = x.data/'Seals'/attempt/'pointer.archive.json'
    pointer = h.verified_pointer(x.data,path,x.seal,False)
    need(pointer['attempt_relative'] == 'Experiments/'+attempt, 'reader_output_scope')
    output = h.member(x.data,pointer['attempt_relative'])
    proof = h.read(output/'result.json')
    native_path = Path(s['report']['cases'][case]['native_pointer']['path'])
    native_pointer = h.read(native_path)
    group.reader_result(proof,case,root,native_pointer,s['pointer'])
    closed,_,request = group.admission.aggregate.owned(owner_folder,
        x.source/h.SCRIPTS/'Analyze-Server15RobustnessBatch.py',2*group.GIB,8,3600)
    need(request['arguments'] == reader_arguments(x,native_path,s['path'],output), 'actual_reader_arguments')
    fresh = reader_module(x.source).readback(x.data,native_path,x.seal,s['path'])
    need(comparable(fresh) == comparable(proof), 'raw_readback_changed')
    need(h.verified_pointer(x.data,path,x.seal,False) == pointer, 'reader_changed_during_readback')
    return dict(case_id=case,analysis_pointer=dict(path=str(path),**record(path)),
        analysis_manifest_sha256=pointer['manifest']['sha256'],reader_owner_path=str(owner_folder),
        reader_job=closed,raw_readback_verified=True,native_replayed=False)


def candidates(s, case, data):
    yield s['ids']['readers'][case],s['pipeline']/('reader-owner-'+case)
    base = s['ids']['cases'][case]
    # Explicit bounded recovery attempts. Original reader and failed recoveries
    # remain unchanged; a directory or a green checkpoint alone is not reuse.
    for number in range(2,100):
        attempt = base+f'-analysis-{number:02d}'
        recovery = s['ids']['pipeline'].removesuffix('-pipeline-01')+f'-reader-recovery-{number:02d}'
        yield attempt,data/'Experiments'/recovery/('reader-owner-'+case)


def previous_readers(x, root, s):
    accepted = {};errors = {}
    for case in s['ids']['cases']:
        for attempt,owner in candidates(s,case,x.data):
            pointer = x.data/'Seals'/attempt/'pointer.archive.json'
            if not pointer.exists():continue
            try:accepted[case] = reader_evidence(x,root,s,case,attempt,owner)
            except Exception as error:errors.setdefault(case,[]).append(dict(attempt=attempt,error=str(error)))
            else:break
    return accepted,errors


def disposition(x, root):
    """Do not classify partial Native work as fresh merely because no seal exists."""
    ids = group.names(root,x.group)
    stage = x.data/'Seals'/ids['stage']/'pointer.archive.json'
    if stage.exists():
        s = stage_context(x,root);accepted,errors = previous_readers(x,root,s)
        return dict(action='reuse' if len(accepted) == 10 else 'readers_only',stage=s,accepted=accepted,errors=errors)
    paths = [x.data/'Experiments'/ids['pipeline'],x.data/'Experiments'/ids['stage'],
        *[x.data/'NativeChecks'/v for v in ids['cases'].values()],
        *[x.data/'Runtime'/v for v in ids['cases'].values()]]
    need(not any(path.exists() for path in paths), 'partial_native_no_automatic_replay')
    if group.claims.REGISTRY.exists():
        registry = group.claims.registry(group.claims.REGISTRY)
        for row in x.rows.values():
            key,_ = group.claims.identity(row['condition'],group.claims.from_source(x.source,row['condition']))
            need(not (registry/key).exists(), 'claimed_native_no_automatic_replay')
    return dict(action='fresh',accepted={},errors={})


def recovery_names(s, number):
    need(type(number) is int and 2 <= number <= 99, 'explicit_recovery_number')
    return (s['ids']['pipeline'].removesuffix('-pipeline-01')+f'-reader-recovery-{number:02d}',
            {case:value+f'-analysis-{number:02d}' for case,value in s['ids']['cases'].items()})


def recovery_worker(x, root, number, request, out):
    """Called in an owned 3 GiB Job; this function never calls NativeGate/claims."""
    s = stage_context(x,root);accepted,errors = previous_readers(x,root,s)
    _,names = recovery_names(s,number)
    pending = [case for case in names if case not in accepted]
    need(pending == request['pending_cases'], 'reader_plan_changed')
    result = dict(kind=KIND,schema_version=1,root_commit=root,group_id=x.group['id'],
        analysis_complete=False,independent_group_audit_complete=False,scientific_matrix_complete=False,
        models_executed=False,native_replayed=False,native_stage_pointer=dict(path=str(s['path']),**record(s['path'])),
        cases=accepted,previous_reader_errors=errors,reader_errors={})
    for case in pending:
        try:
            attempt = names[case];output = x.data/'Experiments'/attempt
            need(not output.exists(), 'fresh_reader_recovery_output')
            ticket = x.pool.admit(Path(request['tickets'][attempt]),case_id=case+'_reader',root_commit=root,
                storage_id=h.ARCHIVE,minimum_bytes=group.META,purpose='analysis')['ticket']
            need(ticket['attempt_id'] == attempt and ticket['owner_nonce'] == request['owner_nonces'][attempt], 'reader_reservation')
            args = reader_arguments(x,Path(s['report']['cases'][case]['native_pointer']['path']),s['path'],output)
            owner = out/('reader-owner-'+case)
            with group.OwnedWorker(python=sys.executable,entry=x.source/h.SCRIPTS/'Analyze-Server15RobustnessBatch.py',
                    arguments=args,output=owner,memory_bytes=2*group.GIB,maximum_processes=8,maximum_wall_seconds=3600) as job:
                closed,stop = group.monitor(job,out,x.data,request['handoff'],output)
            group.verify_closed(closed)
            path,pointer = group.seal_attempt(x.seal,x.data,output,'analysis')
            settled = x.pool.commit_analysis_closed(ticket['token'],pointer,closed)
            group.admission.aggregate.c.quantity_commit_valid(settled)
            need(stop is None and closed['returncode'] == 0, 'reader_failed_native_retained')
            result['cases'][case] = reader_evidence(x,root,s,case,attempt,owner)
        except Exception as error:result['reader_errors'][case] = str(error)
        (out/'worker-result.json').write_bytes(group.admission.aggregate.c.b.encode(result))
    result['analysis_complete'] = len(result['cases']) == 10
    result['independent_group_audit_complete'] = result['analysis_complete']
    (out/'worker-result.json').write_bytes(group.admission.aggregate.c.b.encode(result))
    return result
