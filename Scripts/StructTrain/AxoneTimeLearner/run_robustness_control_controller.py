"""Own the real P7 serial-plus-ten phases; separate aggregate admission follows."""
import argparse
import hashlib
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
import robustness_window_control as c
import robustness_compute_guard as compute
from main_capacity import DiskCapacity, record
from windows_owned_worker import OwnedWorker
from windows_group_reservation import GroupReservation
from windows_group_coordinator import GroupRun
from run_all_span_local_evaluation_pipeline import exclusive_dispatch, tree_bytes
from run_robustness_engineering_pipeline import seal_attempt, verify_closed
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory

GIB = 1024**3
META = 128*1024**2
KIND = 'axone_robustness_control_execution'


def names(root, condition):
    c.need(type(root) is str and re.fullmatch('[0-9a-f]{40}', root), 'controller_source_commit')
    c.native.identifier(condition)
    base = 'p7wc-'+root[:8]+'-'+hashlib.sha256(condition.encode()).hexdigest()[:12]
    cases = {case: base+'-'+('s0' if case == 'serial_0' else 'p'+case[-1])+'-01' for case in c.CASES}
    return {'execution': base+'-execution-01', 'runtimes': base+'-runtimes-01',
            'registry': base+'-registry-01', 'cases': cases,
            'readers': {case: attempt+'-analysis-01' for case, attempt in cases.items()}}


def allocation_requests(ids, condition, root, runtime_bytes):
    c.need(type(runtime_bytes) is int and 0 < 11*runtime_bytes <= 16*GIB, 'controller_runtime_copy_budget')
    rows = []
    for case in c.CASES:
        rows += [dict(attempt_id=ids['cases'][case], case_id=condition, root_commit=root, amount=9*GIB,
                      owner_nonce=str(uuid.uuid4()), purpose='native'),
                 dict(attempt_id=ids['readers'][case], case_id=condition+'_control_reader', root_commit=root, amount=META,
                      owner_nonce=str(uuid.uuid4()), purpose='analysis')]
    for key, amount in [('execution', 2*META), ('runtimes', 11*runtime_bytes), ('registry', META)]:
        rows.append(dict(attempt_id=ids[key], case_id=condition+'_control_'+key, root_commit=root, amount=amount,
                         owner_nonce=str(uuid.uuid4()), purpose='analysis'))
    return rows


def admit_tickets(pool, request, ids, condition, root, runtime_bytes):
    rows = allocation_requests(ids, condition, root, runtime_bytes)
    c.need(set(request['tickets']) == {row['attempt_id'] for row in rows} == set(request['owner_nonces']), 'controller_exact_tickets')
    for row in rows:
        value = pool.admit(Path(request['tickets'][row['attempt_id']]), case_id=row['case_id'], root_commit=root,
            storage_id=c.b.h.ARCHIVE, minimum_bytes=row['amount'], purpose=row['purpose'])['ticket']
        c.need(value['attempt_id'] == row['attempt_id'] and value['owner_nonce'] == request['owner_nonces'][row['attempt_id']],
               'controller_ticket_nonce')


def stop_reason(output, data, handoff):
    if tree_bytes([output]) >= 2*META-4*1024**2:return 'control_metadata_stop_threshold'
    if shutil.disk_usage(data).free < 64*GIB:return 'control_minimum_free_disk'
    return compute.handoff_changed(handoff)


def monitor(job, output, data, handoff, group=False, reader_output=None):
    while True:
        reason = stop_reason(output, data, handoff)
        if reason is None and reader_output is not None and tree_bytes([reader_output]) >= META-4*1024**2:
            reason = 'control_reader_metadata_stop_threshold'
        result = job.cancel() if reason else job.poll()
        if result is not None:return result, reason
        time.sleep(.25 if group else 1.)


def context(args):
    source = args.source_root.resolve(strict=True);data = args.data_root.resolve(strict=True)
    c.need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
           (source/c.b.h.SCRIPTS/'run_robustness_control_controller.py').read_bytes() == Path(__file__).read_bytes(), 'published_controller')
    head = subprocess.run([c.runtime.GIT, '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True, check=True, timeout=30).stdout.decode().strip()
    c.need(head == args.root_commit, 'controller_exact_source')
    seal = c.b.h.load('P7_control_controller_sealer', source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py')
    data, marker, _ = seal.root_identity(data, c.b.h.ARCHIVE)
    recipe = c.b.h.read(source/c.CONTRACT);plan = c.b.h.read(source/c.PLAN)
    condition = c.b.h.read(c.b.h.member(source, plan['condition_record']['workspace_path']))
    c.condition_valid(recipe, condition, c.PREFIX+'serial_0')
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    c.need(record(pool.directory/'capability.json') == condition['capacity_policy']['capability_record'] and
           pool.capability['storage_id'] == c.b.h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
           Path(pool.capability['disk_root']).resolve(strict=True) == data, 'controller_quantity_registry')
    c.need(condition['execution_limits'] == c.runtime.limits(), 'controller_explicit_prospective_limits')
    handoff = c.b.h.read(source/(c.b.BASE+'engineering-pipeline-source-v1/compute-predecessor.json'))
    return SimpleNamespace(source=source, data=data, recipe=recipe, plan=plan, condition=condition, pool=pool, seal=seal, handoff=handoff)


def worker(a):
    raw = a.worker_request.read_bytes();c.need(c.b.h.sha(raw) == a.worker_request_sha256, 'immutable_controller_request')
    request = json.loads(raw)
    c.need(request.get('kind') == 'axone_robustness_control_worker_request' and request.get('schema_version') == 1, 'controller_request_kind')
    args = SimpleNamespace(**request['arguments'])
    for key in ('source_root','data_root','runtime','cache'):setattr(args, key, Path(getattr(args, key)))
    x = context(args);ids = names(args.root_commit, x.condition['id']);out = x.data/'Experiments'/ids['execution']
    c.need(a.worker_request.resolve(strict=True) == out/'worker-request.json', 'controller_request_location')
    with (out/'worker-started.json').open('xb') as f:f.write(c.b.encode({'request_sha256': a.worker_request_sha256}))
    admit_tickets(x.pool, request, ids, x.condition['id'], args.root_commit, request['runtime_bytes'])
    state = {'kind': KIND, 'schema_version': 1, 'analysis_complete': False, 'native_controls_complete': False,
        'root_commit': args.root_commit, 'cases': {}, 'engineering_only': True, 'primary_scientific_replicates': 0,
        'scientific_group_execution_accepted': False, 'independent_group_audit_complete': False, 'finished': False}
    def save():(out/'worker-result.json').write_bytes(c.b.encode(state))
    try:
        handoff = compute.ready(x.data, x.handoff, x.seal);state['handoff_before_serial'] = handoff;save()
        c.recheck(x.source, x.data, x.recipe, x.condition, c.PREFIX+'serial_0', x.seal)
        runtimes = {};specs = {};requests = {}
        base_inventory = inventory(args.runtime.resolve(strict=True))
        c.need(sum(row['bytes'] for row in base_inventory.values()) == request['runtime_bytes'], 'controller_base_runtime_changed')
        for case in c.CASES:
            directory = x.data/'Runtime'/ids['cases'][case]
            c.need(not directory.exists(), 'controller_fresh_runtime')
            shutil.copytree(args.runtime, directory);c.need(inventory(directory) == base_inventory, 'controller_runtime_copy_changed')
            runtimes[case] = {'directory': str(directory), 'inventory': base_inventory}
            ticket = c.b.h.read(request['tickets'][ids['cases'][case]])
            value = {'kind': 'axone_robustness_control_slot_request', 'schema_version': 1, 'source_root': str(x.source),
                'data_root': str(x.data), 'root_commit': args.root_commit, 'runtime': str(directory), 'cache': str(args.cache),
                'case_id': case, 'attempt_id': ids['cases'][case], 'capacity_ticket': request['tickets'][ids['cases'][case]],
                'owner_nonce': ticket['owner_nonce']}
            path = out/('request-'+case+'.json');path.write_bytes(c.b.encode(value));requests[case] = path
            specs[case] = dict(source_root=str(x.source), source_root_commit=args.root_commit, data_root=str(x.data),
                archive_id=c.b.h.ARCHIVE, runtime=str(directory), protocol=str(x.source/c.CONTRACT), test_id=c.PREFIX+case,
                output=str(x.data/'NativeChecks'/ids['cases'][case]), memory_bytes=GIB, wall_seconds=86400)
            state['cases'][case] = {'request': {'path': str(path), **record(path)}}
        (out/'runtime-copies.json').write_bytes(c.b.encode(runtimes));save()
        entry = x.source/c.b.h.SCRIPTS/'run_robustness_control_slot.py'
        argv = lambda case: ['--request', str(requests[case]), '--request-sha256', record(requests[case])['sha256']]
        with OwnedWorker(python=sys.executable, entry=entry, arguments=argv('serial_0'), output=out/'serial-process',
                memory_bytes=2*GIB, maximum_processes=16, maximum_wall_seconds=86700) as job:
            closed, stop = monitor(job, out, x.data, handoff)
        state['serial_owner'] = closed;state['serial_stop_reason'] = stop;save();verify_closed(closed)
        c.need(stop is None and closed['returncode'] == 0, 'controller_serial_failed_no_retry')
        slot_directories = {'serial_0': out/'serial-process'}
        registry = GroupReservation.create(x.data/'GroupWorkers'/ids['execution'], x.data/'Locks/native-worker.lock',
            disk_capacity_bytes=META, memory_capacity_bytes=21*GIB, coordinator_memory_bytes=GIB//2,
            minimum_free_memory_bytes=4*GIB, minimum_free_disk_bytes=64*GIB, maximum_workers=10)
        c.need((os.cpu_count() or 0) >= 10, 'controller_ten_logical_processors_required')
        workers = [dict(case_id=case, python=sys.executable, entry=str(entry),
            arguments=argv(case)+['--native-group-ticket', '../native-'+str(i)+'.json'],
            memory_bytes=2*GIB, maximum_processes=16, maximum_wall_seconds=86700) for i, case in enumerate(c.CASES[1:])]
        with registry:
            with GroupRun(registry, workers, META, before_workers=lambda r,m:
                    c.prepare_tickets(r, m, {case: specs[case] for case in c.CASES[1:]})) as group:
                report, stop = monitor(group, out, x.data, handoff, group=True)
                slot_directories.update({case: item.output for case, item in group.workers.items()})
        (out/'group-run.json').write_bytes(c.b.encode(report));state['group_id'] = group.manifest['group_id']
        state['group_registry'] = str(registry.directory);state['group_stop_reason'] = stop;save()
        # Freeze the entire closed registry, retaining its original path names.
        retained = out/'retained-group-registry';shutil.copytree(registry.directory, retained)
        captured = []
        for file in sorted(registry.directory.rglob('*')):
            if file.is_file():
                rel = file.relative_to(registry.directory);copy = retained/rel
                c.need(record(file) == record(copy), 'controller_registry_copy_changed')
                captured.append({'source_path': str(file), 'retained_relative': copy.relative_to(out).as_posix(), **record(copy)})
        (out/'group-capture.json').write_bytes(c.b.encode({'directory': str(registry.directory), 'files': captured}))
        c.need(report['all_owned_worker_jobs_closed'] is True, 'controller_parallel_closure_unknown')
        state['all_parallel_jobs_closed'] = True;save()
        reader = x.source/c.b.h.SCRIPTS/'Analyze-Server15RobustnessWindowControl.py'
        summaries = {}
        # Read every available member after the whole group closes; one failed
        # member must not suppress another member's retained Native evidence.
        for case in c.CASES:
            row = state['cases'][case]
            try:
                slot = c.b.h.read(slot_directories[case]/'slot-result.json')
                c.need(slot['complete'] is True and slot['native_checks_passed'] is True, 'controller_member_native_failed')
                native_path = Path(slot['native_pointer']['path'])
                c.b.h.verified_pointer(x.data, native_path, x.seal, True)
                row['native_pointer'] = {'path': str(native_path), **record(native_path)}
                analysis = x.data/'Experiments'/ids['readers'][case]
                arguments = ['--data-root', str(x.data), '--gate-pointer', str(native_path), '--archive-adapter', str(x.source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py'),
                    '--archive-adapter-sha256', record(x.source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py')['sha256'], '--output', str(analysis)]
                with OwnedWorker(python=sys.executable, entry=reader, arguments=arguments, output=out/('reader-owner-'+case),
                        memory_bytes=2*GIB, maximum_processes=8, maximum_wall_seconds=3600) as job:
                    closed, reason = monitor(job, out, x.data, handoff, reader_output=analysis)
                row['reader_owner'] = closed;row['reader_stop_reason'] = reason;verify_closed(closed);save()
                c.need((analysis/'result.json').is_file(), 'controller_reader_terminal_missing')
                path, pointer = seal_attempt(x.seal, x.data, analysis, 'analysis')
                ticket = c.b.h.read(request['tickets'][ids['readers'][case]])
                row['reader_quantity_commit'] = x.pool.commit_analysis_closed(ticket['token'], pointer, closed)
                row['analysis_pointer'] = {'path': str(path), **record(path)}
                c.quantity_commit_valid(row['reader_quantity_commit'])
                c.need(reason is None and closed['returncode'] == 0, 'controller_reader_failed_without_native_replay')
                summaries[case] = c.b.h.read(analysis/'result.json')
            except Exception:row['error'] = traceback.format_exc()
            save()
        c.need(stop is None and report['all_workers_completed'] is True and set(summaries) == set(c.CASES), 'controller_eleven_complete_members_required')
        reader_module = c.b.h.load('P7_controller_parity_component', reader)
        state['parity_metadata'] = reader_module.parity(summaries)
        c.need(all(inventory(Path(row['directory'])) == row['inventory'] for row in runtimes.values()), 'controller_retained_runtime_changed')
        state.update(analysis_complete=True, native_controls_complete=True, cases_complete=11,
            runtime_quantity_remains_reserved=True, original_group_registry_quantity_remains_reserved=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save()
    return 0 if state['analysis_complete'] else 1


def run(a):
    x = context(a);ids = names(a.root_commit, x.condition['id']);output = x.data/'Experiments'/ids['execution']
    c.need(not output.exists() and not (x.data/'Seals'/ids['execution']).exists(), 'controller_fresh_output')
    handoff = compute.ready(x.data, x.handoff, x.seal)
    c.recheck(x.source, x.data, x.recipe, x.condition, c.PREFIX+'serial_0', x.seal)
    c.need((os.cpu_count() or 0) >= 10, 'controller_ten_logical_processors_required')
    for case in c.CASES:
        c.need(not (x.data/'Runtime'/ids['cases'][case]).exists() and not (x.data/'NativeChecks'/ids['cases'][case]).exists()
               and not (x.data/'Seals'/ids['cases'][case]).exists() and not (x.data/'Experiments'/ids['readers'][case]).exists(), 'controller_no_retry')
    runtime_bytes = sum(row['bytes'] for row in inventory(a.runtime.resolve(strict=True)).values())
    rows = allocation_requests(ids, x.condition['id'], a.root_commit, runtime_bytes)
    amount = sum(row['amount'] for row in rows)
    with x.pool.transaction() as db:q = x.pool.quantities(db)
    c.need(q['capacity_bytes']-q['reserved_bytes']-q['committed_bytes'] >= amount and
           shutil.disk_usage(x.data).free >= 64*GIB+amount, 'controller_aggregate_capacity')
    tickets = x.pool.reserve_many(rows);output.mkdir()
    request = {'kind': 'axone_robustness_control_worker_request', 'schema_version': 1,
        'arguments': {key: str(value) if isinstance(value, Path) else value for key, value in vars(a).items()},
        'tickets': {key: str(path) for key, path in tickets.items()}, 'runtime_bytes': runtime_bytes,
        'owner_nonces': {row['attempt_id']: row['owner_nonce'] for row in rows}}
    path = output/'worker-request.json';path.write_bytes(c.b.encode(request))
    with OwnedWorker(python=sys.executable, entry=Path(__file__),
            arguments=['--worker-request', str(path), '--worker-request-sha256', record(path)['sha256']],
            output=output/'controller-owner', memory_bytes=22*GIB, maximum_processes=64, maximum_wall_seconds=216000) as job:
        closed, reason = monitor(job, output, x.data, handoff)
    verify_closed(closed)
    value = c.b.h.read(output/'worker-result.json') if (output/'worker-result.json').exists() else {}
    result = dict(value, kind=KIND, schema_version=1, analysis_complete=value.get('analysis_complete') is True and
        closed['returncode'] == 0 and reason is None, owned_controller_result=closed, controller_stop_reason=reason,
        independent_group_audit_complete=False, scientific_group_execution_accepted=False,
        runtime_and_original_registry_reservations_retained_without_automatic_release=True)
    (output/'result.json').write_bytes(c.b.encode(result))
    pointer_path, pointer = seal_attempt(x.seal, x.data, output, 'analysis')
    ticket = c.b.h.read(tickets[ids['execution']])
    settlement = x.pool.commit_analysis_closed(ticket['token'], pointer, closed)
    c.quantity_commit_valid(settlement)
    return {'execution_pointer': str(pointer_path), 'execution_quantity_commit': settlement,
            'analysis_complete': result['analysis_complete'], 'independent_group_audit_complete': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker-request', type=Path);p.add_argument('--worker-request-sha256')
    for key in ('source-root','data-root','runtime','cache'):p.add_argument('--'+key, type=Path)
    p.add_argument('--root-commit')
    a = p.parse_args();sys.dont_write_bytecode = True
    c.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'controller_server15_only')
    os.environ['PATH'] = str(Path(c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    if a.worker_request is not None:return worker(a)
    with exclusive_dispatch(compute.CONTROL/'local-evaluation-admission-worker.lock'):
        result = run(a)
    print(json.dumps(result));return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
