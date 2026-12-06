"""One whole scientific P7 group: ten owned Native slots, then ten readers."""
import argparse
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

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_native_contract as native
import robustness_group_admission as admission
import robustness_archived_group as archived
import robustness_group_plan as plan
import robustness_primary_claim as claims
import robustness_compute_guard as compute
from main_capacity import DiskCapacity, record
from windows_owned_worker import OwnedWorker
from windows_group_reservation import GroupReservation
from windows_group_coordinator import GroupRun
from run_all_span_local_evaluation_pipeline import exclusive_dispatch, tree_bytes
from run_robustness_engineering_pipeline import seal_attempt, verify_closed, verify_reader

h = native.h
GIB = 1024**3
META = 128*1024**2
KIND = 'axone_robustness_native_group_pipeline'


def need(value, reason):
    if not value:
        raise ValueError('P7_native_group_'+reason)


def names(root, group):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}', root), 'root_commit')
    tasks = plan.pending(group)['declared_tasks'];base = 'p7g-'+root[:8]+'-'+group['id']
    cases = {task['case_id']:base+f'-c{i:02d}-01' for i, task in enumerate(tasks)}
    return dict(pipeline=base+'-pipeline-01', stage=base+'-native-01', registry=base+'-registry-01',
        runtimes=base+'-runtimes-01', cases=cases, readers={case:value+'-analysis-01' for case,value in cases.items()})


def allocations(ids, tasks, root, runtime_bytes):
    need(type(runtime_bytes) is int and 0 < 10*runtime_bytes <= 16*GIB, 'runtime_copy_budget')
    rows = []
    for task in tasks:
        case = task['case_id']
        for attempt, amount, purpose, label in [(ids['cases'][case],9*GIB,'native',case),
                (ids['readers'][case],META,'analysis',case+'_reader')]:
            rows.append(dict(attempt_id=attempt,case_id=label,root_commit=root,amount=amount,
                             purpose=purpose,owner_nonce=str(uuid.uuid4())))
    for key,amount in [('pipeline',2*META),('stage',2*META),('registry',META),('runtimes',10*runtime_bytes)]:
        rows.append(dict(attempt_id=ids[key],case_id='p7_'+key,root_commit=root,amount=amount,
                         purpose='analysis',owner_nonce=str(uuid.uuid4())))
    need(len(rows) == 24 and len({row['attempt_id'] for row in rows}) == 24, 'exact_24_allocations')
    return rows


def stop_reason(output, data, handoff, reader=None):
    if tree_bytes([output]) >= 2*META-4*1024**2:return 'pipeline_metadata_stop_threshold'
    if reader is not None and tree_bytes([reader]) >= META-4*1024**2:return 'reader_metadata_stop_threshold'
    if shutil.disk_usage(data).free < 64*GIB:return 'minimum_free_disk'
    return compute.handoff_changed(handoff)


def monitor(job, output, data, handoff, reader=None):
    while True:
        reason = stop_reason(output,data,handoff,reader)
        result = job.cancel() if reason else job.poll()
        if result is not None:return result,reason
        time.sleep(1.)


def context(args):
    source = args.source_root.resolve(strict=True);data = args.data_root.resolve(strict=True)
    need(source == Path(r'C:\Projects\nmsdk-axone-sdks')/args.root_commit[:8] and
         (source/h.SCRIPTS/Path(__file__).name).read_bytes() == Path(__file__).read_bytes(), 'published_compiled_controller')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(source)['root']['head'] == args.root_commit, 'exact_source_root')
    seal = h.load('P7_scientific_group_sealer', source/h.SCRIPTS/'Seal-Server15Attempt.py')
    data, marker, _ = seal.root_identity(data,h.ARCHIVE)
    index = h.read(source/native.BASE/'window-group-plan-v1/index.json')
    need(index['kind'] == 'axone_robustness_native_group_plan_index' and index['scope'] == native.FULL and
         index['model_count'] == 310 and index['source_task_count'] == 16740 and index['group_count'] == 1674 and
         type(args.group_ordinal) is int and 0 <= args.group_ordinal < 1674, 'full_group_plan_and_selection')
    ref = index['groups'][args.group_ordinal];path = admission.checked_source_record(source,ref)
    group = h.read(path);selection = plan.pending(group);tasks = selection['declared_tasks']
    need(group['ordinal'] == args.group_ordinal, 'group_ordinal')
    rows = {};pool = None;policy = None
    for task in tasks:
        condition_path = admission.checked_source_record(source,task['condition_record'])
        protocol_path = admission.checked_source_record(source,task['protocol_record'])
        condition,recipe = h.read(condition_path),h.read(protocol_path)
        admission.recipe_valid(recipe,native.PREFIX+task['case_id'])
        native.condition_valid(recipe,condition,native.PREFIX+task['case_id'])
        if policy is None:policy = condition['capacity_policy'];pool = DiskCapacity(policy['registry_directory'])
        need(condition['capacity_policy'] == policy and task['execution_limits'] == condition['execution_limits'], 'one_quantity_policy')
        rows[task['case_id']] = dict(condition=condition,recipe=recipe,condition_path=condition_path,protocol_path=protocol_path)
    need(record(pool.directory/'capability.json') == policy['capability_record'] and
         pool.capability['storage_id'] == h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
         Path(pool.capability['disk_root']).resolve(strict=True) == data, 'quantity_registry')
    return SimpleNamespace(source=source,data=data,seal=seal,group=group,group_path=path,tasks=tasks,rows=rows,pool=pool)


def preflight(args, x):
    compute.require_idle(compute.process_inventory())
    control = admission.verify_control(x.data,x.source,args.root_commit,x.seal,args.control_analysis_pointer,args.control_execution_pointer)
    execution = h.member(x.data,h.read(args.control_execution_pointer)['attempt_relative'])
    handoff = h.read(execution/'result.json')['handoff_before_serial']
    need(handoff['P4_barrier_mode'] in ('closed_training_matrix_read_back','completed_main_evaluation_read_back','completed_distributed_main_evaluation_read_back') and
         compute.handoff_changed(handoff) is None, 'unchanged_completed_P4_boundary')
    inventory = admission.common.inventory(args.runtime.resolve(strict=True))
    need(inventory == control['runtime_inventory'] and (os.cpu_count() or 0) >= 10, 'qualified_runtime_and_ten_CPUs')
    for case,row in x.rows.items():
        native.recheck(x.source,x.data,row['recipe'],row['condition'],native.PREFIX+case,x.seal)
    return handoff,inventory


def admit_allocations(x, request, ids, root):
    rows = allocations(ids,x.tasks,root,request['runtime_bytes'])
    need(set(request['tickets']) == set(request['owner_nonces']) == {row['attempt_id'] for row in rows}, 'all_reserved_tickets')
    for row in rows:
        ticket = x.pool.admit(Path(request['tickets'][row['attempt_id']]),case_id=row['case_id'],root_commit=root,
            storage_id=h.ARCHIVE,minimum_bytes=row['amount'],purpose=row['purpose'])['ticket']
        need(ticket['attempt_id'] == row['attempt_id'] and ticket['owner_nonce'] == request['owner_nonces'][row['attempt_id']],
             'reservation_owner_nonce')


def slot(a):
    raw = a.slot_request.read_bytes();need(h.sha(raw) == a.slot_request_sha256, 'immutable_slot_request')
    r = json.loads(raw);need(r.get('kind') == 'axone_robustness_native_group_slot_request' and r.get('schema_version') == 1,
                              'slot_request_kind')
    source = Path(r['source_root']).resolve(strict=True);data = Path(r['data_root']).resolve(strict=True)
    need(source == Path(r'C:\Projects\nmsdk-axone-sdks')/r['root_commit'][:8] and
         (source/h.SCRIPTS/Path(__file__).name).read_bytes() == Path(__file__).read_bytes(), 'published_slot')
    condition_path = source/r['condition_path'];protocol = source/r['protocol_path']
    condition,recipe = h.read(condition_path),h.read(protocol)
    admission.recipe_valid(recipe,native.PREFIX+r['case_id'])
    native.condition_valid(recipe,condition,native.PREFIX+r['case_id']);native.execution_scope(recipe,a.native_group_ticket)
    parent = claims.from_source(source,condition)
    need(record(claims.existing(claims.REGISTRY,condition,parent,r['root_commit'],r['attempt_id'])) == r['primary_claim_record'],
         'slot_permanent_claim')
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    ticket = pool.admit(Path(r['capacity_ticket']),case_id=r['case_id'],root_commit=r['root_commit'],storage_id=h.ARCHIVE,
        minimum_bytes=9*GIB,purpose='native')['ticket']
    need(ticket['attempt_id'] == r['attempt_id'] and ticket['owner_nonce'] == r['owner_nonce'], 'slot_native_quota')
    with Path('slot-started.json').open('xb') as f:f.write(h.sha(raw).encode())
    output = data/'NativeChecks'/r['attempt_id'];need(not output.exists(), 'no_native_retry')
    state = dict(kind='axone_robustness_native_group_slot_result',schema_version=1,case_id=r['case_id'],
        complete=False,native_checks_passed=False,native_started=False)
    try:
        argv = ['--source-root',str(source),'--runtime',r['runtime'],'--cache',r['cache'],'--protocol',str(protocol),
            '--data-root',str(data),'--output',str(output),'--archive-id',h.ARCHIVE,'--expected-root-commit',r['root_commit'],
            '--case-id',native.PREFIX+r['case_id'],'--partition','all','--wall-seconds','86400','--memory-bytes',str(GIB),
            '--main-condition',str(condition_path),'--capacity-reservation',r['capacity_ticket'],
            '--native-group-ticket',str(a.native_group_ticket.resolve(strict=True))]
        command = [sys.executable,'-I','-S','-B',str(source/h.SCRIPTS/'Run-Server15NativeGate.py'),*argv]
        Path('native-command.json').write_bytes(admission.aggregate.c.b.encode({'arguments':command}))
        state['native_started'] = True
        done = subprocess.run(command,creationflags=subprocess.CREATE_NO_WINDOW);state['native_controller_returncode'] = done.returncode
        need((output/'result.json').is_file(), 'native_terminal_missing_reservation_retained')
        seal = h.load('P7_native_slot_sealer',source/h.SCRIPTS/'Seal-Server15Attempt.py')
        path,pointer = seal_attempt(seal,data,output,'native')
        settlement = pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        admission.aggregate.c.quantity_commit_valid(settlement)
        state.update(native_pointer={'path':str(path),**record(path)},native_checks_passed=pointer['status']['native_checks_passed'],
            native_quantity_commit=settlement,complete=done.returncode == 0)
    except Exception:state['error'] = traceback.format_exc()
    Path('slot-result.json').write_bytes(admission.aggregate.c.b.encode(state))
    return 0 if state['complete'] and state['native_checks_passed'] is True else 1


def retained_registry(registry, stage):
    retained = stage/'retained-group-registry';shutil.copytree(registry,retained);rows = []
    for file in sorted(registry.rglob('*')):
        if file.is_file():
            copy = retained/file.relative_to(registry);need(record(file) == record(copy), 'registry_copy_changed')
            rows.append(dict(source_path=str(file),retained_relative=copy.relative_to(stage).as_posix(),**record(copy)))
    (stage/'group-capture.json').write_bytes(admission.aggregate.c.b.encode({'directory':str(registry),'files':rows}))


def reader_result(proof, case, root, native_pointer, stage_pointer):
    verify_reader(proof,case,root,native_pointer)
    need(proof['archived_group_evidence']['group_manifest_sha256'] == stage_pointer['manifest']['sha256'] and
         proof['archived_group_evidence']['case_id'] == case and
         proof['archived_group_evidence']['runtime_execution_authorized'] is False, 'reader_native_stage_link')


def settle_stage(x, ids, tickets, value, closed):
    verify_closed(closed)
    if value.get('native_stage_pointer') is None:return None
    stage_path = Path(value['native_stage_pointer']['path']).resolve(strict=True)
    need(stage_path == x.data/'Seals'/ids['stage']/'pointer.archive.json' and
         record(stage_path) == {k:value['native_stage_pointer'][k] for k in ('bytes','sha256')}, 'sealed_stage_pointer_changed')
    pointer = h.verified_pointer(x.data,stage_path,x.seal,False)
    need(pointer['attempt_relative'] == 'Experiments/'+ids['stage'], 'stage_quantity_output_identity')
    ticket = h.read(tickets[ids['stage']]);settled = x.pool.commit_analysis_closed(ticket['token'],pointer,closed)
    admission.aggregate.c.quantity_commit_valid(settled)
    return settled


def worker(a):
    raw = a.worker_request.read_bytes();need(h.sha(raw) == a.worker_request_sha256, 'immutable_coordinator_request')
    request = json.loads(raw);need(request.get('kind') == 'axone_robustness_native_group_worker_request' and
        request.get('schema_version') == 1, 'coordinator_request_kind')
    args = SimpleNamespace(**request['arguments'])
    for key in ('source_root','data_root','runtime','cache','control_analysis_pointer','control_execution_pointer'):
        setattr(args,key,Path(getattr(args,key)))
    x = context(args);ids = names(args.root_commit,x.group);out = x.data/'Experiments'/ids['pipeline']
    need(a.worker_request.resolve(strict=True) == out/'worker-request.json', 'coordinator_request_location')
    with (out/'worker-started.json').open('xb') as f:f.write(h.sha(raw).encode())
    admit_allocations(x,request,ids,args.root_commit)
    handoff,base_inventory = preflight(args,x)
    state = dict(kind=KIND,schema_version=1,root_commit=args.root_commit,analysis_complete=False,
        independent_group_audit_complete=False,scientific_matrix_complete=False,finished=False,cases={})
    save = lambda:(out/'worker-result.json').write_bytes(admission.aggregate.c.b.encode(state))
    try:
        specifications = {};bindings = {};slot_paths = {};runtimes = {};entry = x.source/h.SCRIPTS/Path(__file__).name
        for task in x.tasks:
            case = task['case_id'];row = x.rows[case];runtime = x.data/'Runtime'/ids['cases'][case]
            need(not runtime.exists(), 'fresh_private_runtime');shutil.copytree(args.runtime,runtime)
            need(admission.common.inventory(runtime) == base_inventory, 'private_runtime_changed')
            claim = Path(request['claims'][case]['path'])
            need(record(claim) == {k:request['claims'][case][k] for k in ('bytes','sha256')}, 'claim_changed')
            value = dict(kind='axone_robustness_native_group_slot_request',schema_version=1,source_root=str(x.source),
                data_root=str(x.data),root_commit=args.root_commit,case_id=case,attempt_id=ids['cases'][case],runtime=str(runtime),
                cache=str(args.cache),condition_path=row['condition_path'].relative_to(x.source).as_posix(),
                protocol_path=row['protocol_path'].relative_to(x.source).as_posix(),capacity_ticket=request['tickets'][ids['cases'][case]],
                owner_nonce=request['owner_nonces'][ids['cases'][case]],primary_claim_record=record(claim))
            path = out/('slot-'+case+'.json');path.write_bytes(admission.aggregate.c.b.encode(value));slot_paths[case] = path
            specifications[case] = dict(source_root=str(x.source),source_root_commit=args.root_commit,data_root=str(x.data),archive_id=h.ARCHIVE,
                runtime=str(runtime),protocol=str(row['protocol_path']),test_id=native.PREFIX+case,
                output=str(x.data/'NativeChecks'/ids['cases'][case]),memory_bytes=GIB,wall_seconds=86400)
            bindings[case] = dict(kind=admission.KIND,schema_version=1,condition={'path':str(row['condition_path']),**record(row['condition_path'])},
                group_plan={'path':str(x.group_path),**record(x.group_path)},control_analysis_pointer={'path':str(args.control_analysis_pointer),**record(args.control_analysis_pointer)},
                control_execution_pointer={'path':str(args.control_execution_pointer),**record(args.control_execution_pointer)},primary_claim={'path':str(claim),**record(claim)},
                capacity_ticket={'path':request['tickets'][ids['cases'][case]],**record(request['tickets'][ids['cases'][case]])})
            runtimes[case] = dict(directory=str(runtime),inventory=base_inventory)
        (out/'runtime-copies.json').write_bytes(admission.aggregate.c.b.encode(runtimes))
        registry = GroupReservation.create(x.data/'GroupWorkers'/ids['registry'],x.data/'Locks/native-worker.lock',
            disk_capacity_bytes=META,memory_capacity_bytes=21*GIB,coordinator_memory_bytes=GIB//2,
            minimum_free_memory_bytes=4*GIB,minimum_free_disk_bytes=64*GIB,maximum_workers=10)
        workers = [dict(case_id=task['case_id'],python=sys.executable,entry=str(entry),memory_bytes=2*GIB,maximum_processes=16,
            maximum_wall_seconds=86700,arguments=['--slot-request',str(slot_paths[task['case_id']]),'--slot-request-sha256',
                record(slot_paths[task['case_id']])['sha256'],'--native-group-ticket','../native-'+str(i)+'.json']) for i,task in enumerate(x.tasks)]
        with registry:
            with GroupRun(registry,workers,META,before_workers=lambda r,m:admission.prepare_tickets(r,m,specifications,bindings,x.seal)) as group:
                closed,stop = monitor(group,out,x.data,handoff)
                slots = {case:item.output for case,item in group.workers.items()}
        need(closed['all_owned_worker_jobs_closed'] is True, 'native_worker_closure_unknown')
        stage = x.data/'Experiments'/ids['stage'];stage.mkdir();retained_registry(registry.directory,stage)
        (stage/'group-run.json').write_bytes(admission.aggregate.c.b.encode(closed))
        for name,target in [('owned-process.json','coordinator-owned-process.json'),('request.json','coordinator-request.json')]:
            shutil.copyfile(out/'controller-owner'/name,stage/target)
        stage_cases = {}
        for case in ids['cases']:
            result = h.read(slots[case]/'slot-result.json') if (slots[case]/'slot-result.json').exists() else {}
            stage_cases[case] = result
        complete = stop is None and closed['all_workers_completed'] is True and all(
            value.get('complete') is True and value.get('native_checks_passed') is True for value in stage_cases.values())
        stage_result = dict(kind=archived.KIND,schema_version=1,root_commit=args.root_commit,group_id=group.manifest['group_id'],
            analysis_complete=complete,native_group_complete=complete,all_owned_worker_jobs_closed=True,
            independent_group_audit_complete=False,scientific_matrix_complete=False,cases=stage_cases,
            producer_sha256=h.sha(Path(__file__).read_bytes()),stop_reason=stop)
        (stage/'result.json').write_bytes(admission.aggregate.c.b.encode(stage_result))
        stage_path,stage_pointer = seal_attempt(x.seal,x.data,stage,'analysis');state['native_stage_pointer'] = {'path':str(stage_path),**record(stage_path)}
        # The stage is sealed now, but its producing coordinator Job still runs
        # readers. Account its bytes only after that actual Job closes in run().
        need(complete, 'native_group_failed_no_automatic_replay');save()
        for case in ids['cases']:
            row = {};state['cases'][case] = row
            try:
                analysis = x.data/'Experiments'/ids['readers'][case];native_path = Path(stage_cases[case]['native_pointer']['path'])
                argv = ['--data-root',str(x.data),'--gate-pointer',str(native_path),'--native-group-pointer',str(stage_path),
                    '--archive-adapter',str(x.source/h.SCRIPTS/'Seal-Server15Attempt.py'),'--archive-adapter-sha256',
                    record(x.source/h.SCRIPTS/'Seal-Server15Attempt.py')['sha256'],'--output',str(analysis)]
                with OwnedWorker(python=sys.executable,entry=x.source/h.SCRIPTS/'Analyze-Server15RobustnessBatch.py',arguments=argv,
                    output=out/('reader-owner-'+case),memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600) as job:
                    reader_closed,reader_stop = monitor(job,out,x.data,handoff,analysis)
                verify_closed(reader_closed);row.update(reader_owner=reader_closed,reader_stop_reason=reader_stop)
                path,pointer = seal_attempt(x.seal,x.data,analysis,'analysis')
                ticket = h.read(request['tickets'][ids['readers'][case]])
                settlement = x.pool.commit_analysis_closed(ticket['token'],pointer,reader_closed);admission.aggregate.c.quantity_commit_valid(settlement)
                row.update(analysis_pointer={'path':str(path),**record(path)},analysis_quantity_commit=settlement)
                need(reader_stop is None and reader_closed['returncode'] == 0, 'independent_reader_failed_native_retained')
                proof = h.read(analysis/'result.json');reader_result(proof,case,args.root_commit,h.read(native_path),stage_pointer)
                row['analysis_complete'] = True
            except Exception:row['error'] = traceback.format_exc()
            save()
        state['analysis_complete'] = len(state['cases']) == 10 and all(value.get('analysis_complete') is True for value in state['cases'].values())
        state['independent_group_audit_complete'] = state['analysis_complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save()
    return 0 if state['analysis_complete'] else 1


def run(a):
    x = context(a);ids = names(a.root_commit,x.group);handoff,inventory = preflight(a,x)
    for path in [x.data/'Experiments'/ids['pipeline'],x.data/'Experiments'/ids['stage'],
            *[x.data/'NativeChecks'/value for value in ids['cases'].values()],
            *[x.data/'Runtime'/value for value in ids['cases'].values()],
            *[x.data/'Experiments'/value for value in ids['readers'].values()]]:
        need(not path.exists(), 'fresh_group_paths_no_replay')
    rows = allocations(ids,x.tasks,a.root_commit,sum(row['bytes'] for row in inventory.values()))
    with x.pool.transaction() as db:quantities = x.pool.quantities(db)
    amount = sum(row['amount'] for row in rows)
    need(quantities['capacity_bytes']-quantities['reserved_bytes']-quantities['committed_bytes'] >= amount and
         shutil.disk_usage(x.data).free >= 64*GIB+amount, 'whole_group_quantity_capacity')
    if claims.REGISTRY.exists():
        registry = claims.registry(claims.REGISTRY)
        for row in x.rows.values():
            key,_ = claims.identity(row['condition'],claims.from_source(x.source,row['condition']))
            need(not (registry/key).exists(), 'primary_already_claimed_no_replay')
    tickets = x.pool.reserve_many(rows)
    claims.REGISTRY.mkdir(exist_ok=True)
    claims.registry(claims.REGISTRY)
    claimed = {}
    for case,row in x.rows.items():
        path = claims.acquire(claims.REGISTRY,row['condition'],claims.from_source(x.source,row['condition']),a.root_commit,ids['cases'][case])
        claimed[case] = {'path':str(path),**record(path)}
    out = x.data/'Experiments'/ids['pipeline'];out.mkdir()
    request = dict(kind='axone_robustness_native_group_worker_request',schema_version=1,
        arguments={key:str(value) if isinstance(value,Path) else value for key,value in vars(a).items()},
        tickets={key:str(path) for key,path in tickets.items()},runtime_bytes=sum(row['bytes'] for row in inventory.values()),
        owner_nonces={row['attempt_id']:row['owner_nonce'] for row in rows},claims=claimed)
    path = out/'worker-request.json';path.write_bytes(admission.aggregate.c.b.encode(request))
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker-request',str(path),
        '--worker-request-sha256',record(path)['sha256']],output=out/'controller-owner',memory_bytes=22*GIB,
        maximum_processes=64,maximum_wall_seconds=216000) as job:
        closed,stop = monitor(job,out,x.data,handoff)
    verify_closed(closed);value = h.read(out/'worker-result.json') if (out/'worker-result.json').exists() else {}
    complete = value.get('analysis_complete') is True and closed['returncode'] == 0 and stop is None
    result = dict(value,kind=KIND,schema_version=1,analysis_complete=complete,independent_group_audit_complete=complete,
        scientific_matrix_complete=False,owned_controller_result=closed,controller_stop_reason=stop,
        runtime_and_registry_reservations_remain_held=True)
    result['native_stage_quantity_commit'] = settle_stage(x,ids,tickets,value,closed)
    (out/'result.json').write_bytes(admission.aggregate.c.b.encode(result));pointer_path,pointer = seal_attempt(x.seal,x.data,out,'analysis')
    ticket = h.read(tickets[ids['pipeline']]);settled = x.pool.commit_analysis_closed(ticket['token'],pointer,closed)
    admission.aggregate.c.quantity_commit_valid(settled)
    return dict(analysis_complete=complete,execution_pointer=str(pointer_path),execution_quantity_commit=settled,
                scientific_matrix_complete=False,native_replayed=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('worker-request','slot-request','native-group-ticket','source-root','data-root','runtime','cache',
                'control-analysis-pointer','control-execution-pointer'):p.add_argument('--'+key,type=Path)
    for key in ('worker-request-sha256','slot-request-sha256','root-commit'):p.add_argument('--'+key)
    p.add_argument('--group-ordinal',type=int);a = p.parse_args();sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    os.environ['PATH'] = str(Path(admission.aggregate.c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    if a.slot_request is not None:
        need(a.worker_request is None and a.native_group_ticket is not None, 'one_owned_slot_role');return slot(a)
    if a.worker_request is not None:
        need(a.native_group_ticket is None, 'coordinator_has_no_native_slot');return worker(a)
    need(all(getattr(a,key) is not None for key in ('source_root','data_root','runtime','cache','root_commit','group_ordinal',
        'control_analysis_pointer','control_execution_pointer')), 'complete_group_arguments')
    with exclusive_dispatch(compute.CONTROL/'local-evaluation-admission-worker.lock'):result = run(a)
    print(json.dumps(result));return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
