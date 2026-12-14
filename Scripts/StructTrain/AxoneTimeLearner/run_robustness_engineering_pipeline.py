"""One engineering P7 Native plus a contained reader; never a full study shortcut."""
import argparse
from contextlib import redirect_stdout, nullcontext
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
import traceback
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
import robustness_native_contract as native
import robustness_runtime_projection as runtime
import robustness_compute_guard as compute
import robustness_primary_claim as claims
from main_capacity import DiskCapacity, record
from run_all_span_local_evaluation_pipeline import exclusive_dispatch, tree_bytes
from windows_owned_worker import OwnedWorker

META = 128*1024**2
MARGIN = 4*1024**2


def need(value, reason):
    if not value:
        raise ValueError('P7_engineering_'+reason)


def layout(root, case, only, number):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}', root) and native.identifier(case), 'source_and_case')
    need(type(only) is bool and type(number) is int and 1 <= number <= 99 and
         ((not only and number == 1) or (only and number >= 2)), 'reader_only_number')
    attempt = 'p7e-'+root[:8]+'-'+h.sha(case.encode())[:12]+'-01'
    return {'native': attempt, 'analysis': attempt+f'-analysis-{number:02d}',
            'pipeline': attempt+f'-pipeline-{number:02d}'}


def allocation_requests(names, case, root, only):
    rows = [dict(attempt_id=names['analysis'], case_id=case+'_reader', root_commit=root, amount=META,
                 owner_nonce=str(uuid.uuid4()), purpose='analysis'),
            dict(attempt_id=names['pipeline'], case_id=case+'_pipeline', root_commit=root, amount=META,
                 owner_nonce=str(uuid.uuid4()), purpose='analysis')]
    if not only:
        rows.insert(0, dict(attempt_id=names['native'], case_id=case, root_commit=root,
                            amount=runtime.limits()['maximum_primary_bytes']+runtime.GIB,
                            owner_nonce=str(uuid.uuid4()), purpose='native'))
    return rows


def output_stop(paths, free_bytes):
    if tree_bytes(paths) >= META-MARGIN:
        return 'metadata_stop_threshold'
    if free_bytes < runtime.limits()['minimum_free_bytes']:
        return 'minimum_free_disk_bytes'
    return None


def monitor_worker(job, paths, data, handoff=None):
    while True:
        reason = output_stop(paths, shutil.disk_usage(data).free)
        if reason is None and handoff is not None:
            reason = compute.handoff_changed(handoff)
        result = job.cancel() if reason else job.poll()
        if result is not None:
            return result, reason
        time.sleep(1.)


def verify_reader(result, case, root, native_pointer):
    need(result.get('kind') == 'axone_robustness_batch_analysis' and result.get('analysis_complete') is True and
         result.get('native_execution_verified') is True and result.get('case_id') == case and
         result.get('source_commit') == root and result.get('native_manifest_sha256') == native_pointer['manifest']['sha256'] and
         result.get('models_executed') is False and result.get('training_performed') is False and
         result.get('calibration_performed') is False, 'independent_reader_identity_and_scope')


def verify_closed(job):
    need(job.get('kind') == 'axone_windows_owned_worker_result' and job.get('ownership_scope') == 'bound_windows_worker_job' and
         job.get('all_processes_closed') is True and type(job.get('returncode')) in (int, type(None)), 'owned_worker_closure_required')


def admit_tickets(pool, request, names, case, root, only):
    expected = allocation_requests(names, case, root, only)
    need(set(request['tickets']) == {row['attempt_id'] for row in expected} == set(request['owner_nonces']), 'exact_preallocated_tickets')
    result = {}
    for row in expected:
        value = pool.admit(Path(request['tickets'][row['attempt_id']]), case_id=row['case_id'], root_commit=root,
                           storage_id=h.ARCHIVE, minimum_bytes=row['amount'], purpose=row['purpose'])['ticket']
        need(value['attempt_id'] == row['attempt_id'] and value['owner_nonce'] == request['owner_nonces'][row['attempt_id']],
             'preallocated_ticket_owner')
        result[row['attempt_id']] = value
    return result


def native_case(c, path, case, root):
    reader = h.load('P7_engineering_native_reader', c.source/(h.SCRIPTS+'Analyze-Server15RobustnessBatch.py'))
    value = reader.native_case(c.data, path, c.seal)
    need(value['case_id'] == case and h.read(value['gate']/'runtime.json')['source_closure']['root']['head'] == root,
         'sealed_native_case_and_source')
    return value


def seal_attempt(seal, data, folder, role):
    pointer = data/'Seals'/folder.name/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=data, archive_id=h.ARCHIVE, attempt=folder,
            role=role, seal_id=folder.name, maximum_bytes=16*runtime.GIB, maximum_files=1000000))
        seal.verify(SimpleNamespace(data_root=data, archive_id=h.ARCHIVE, verify_pointer=pointer,
            maximum_bytes=16*runtime.GIB, maximum_files=1000000))
    return pointer, h.read(pointer)


def context(args):
    source = args.source_root.resolve(strict=True)
    need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
         h.member(source, h.SCRIPTS+'run_robustness_engineering_pipeline.py').read_bytes() == Path(__file__).read_bytes(), 'published_source')
    head = subprocess.run([runtime.GIT, '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True, check=True, timeout=30).stdout.decode().strip()
    need(head == args.root_commit, 'exact_source_root')
    seal = h.load('P7_engineering_sealer', source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data, marker, _ = seal.root_identity(args.data_root, h.ARCHIVE)
    condition = h.read(h.member(source, runtime.b.OUTPUT+'conditions/'+args.condition_id+'.json'))
    protocol = args.protocol.resolve(strict=True)
    need(protocol.is_relative_to(source) and protocol.relative_to(source).as_posix().startswith(runtime.PROTOCOLS), 'published_protocol_path')
    recipe = h.read(protocol);native.condition_valid(recipe, condition, native.PREFIX+args.condition_id)
    need(recipe['scope'] == runtime.b.ENGINEERING, 'single_engineering_parent_only')
    native.execution_scope(recipe, None)
    if not args.analysis_only:
        need(args.handoff_contract is not None and args.handoff_contract.resolve(strict=True) ==
             h.member(source, runtime.b.BASE+'engineering-pipeline-source-v1/compute-predecessor.json'), 'published_handoff_contract')
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    need(record(pool.directory/'capability.json') == condition['capacity_policy']['capability_record'] and
         pool.capability['storage_id'] == h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
         Path(pool.capability['disk_root']).resolve(strict=True) == data, 'quantity_registry_binding')
    return SimpleNamespace(source=source, data=data, condition=condition, recipe=recipe, protocol=protocol, seal=seal, pool=pool)


def worker(args):
    request_path = args.worker_request.resolve(strict=True);raw = request_path.read_bytes()
    need(h.sha(raw) == args.worker_request_sha256, 'immutable_worker_request')
    request = json.loads(raw)
    need(request.get('kind') == 'axone_robustness_engineering_worker_request' and request.get('schema_version') == 1, 'worker_request_scope')
    a = SimpleNamespace(**request['arguments'])
    for key in ('source_root', 'data_root', 'protocol', 'runtime', 'cache', 'handoff_contract'):
        if getattr(a, key) is not None:setattr(a, key, Path(getattr(a, key)))
    c = context(a);names = layout(a.root_commit, a.condition_id, a.analysis_only, a.analysis_number)
    output = c.data/'Experiments'/names['pipeline'];native_out = c.data/'NativeChecks'/names['native']
    analysis = c.data/'Experiments'/names['analysis'];adapter = c.source/(h.SCRIPTS+'Seal-Server15Attempt.py')
    need(request_path == output/'worker-request.json' and output.is_dir() and
         not (output/'worker-result.json').exists() and not (c.data/'Seals'/names['pipeline']).exists(), 'fresh_owned_worker_namespace')
    with (output/'worker-started.json').open('xb') as stream:
        stream.write(runtime.b.encode({'worker_pid': os.getpid(), 'immutable_request_sha256': h.sha(raw)}))
    admit_tickets(c.pool, request, names, a.condition_id, a.root_commit, a.analysis_only)
    result = {'kind': 'axone_robustness_engineering_worker', 'schema_version': 1, 'case_id': a.condition_id,
              'root_commit': a.root_commit, 'analysis_complete': False, 'native_started': False, 'reader_started': False,
              'scientific_matrix_complete': False, 'training_performed': False, 'finished': False}
    def save():
        (output/'worker-result.json').write_bytes(runtime.b.encode(result))
    try:
        parent = native.recheck(c.source, c.data, c.recipe, c.condition, native.PREFIX+a.condition_id, c.seal)
        result['parent_admission_before'] = parent;save()
        if not a.analysis_only:
            handoff = compute.ready(c.data, h.read(a.handoff_contract), c.seal)
            result['handoff_before_native'] = handoff;save()
            claims.REGISTRY.mkdir(exist_ok=True)
            claim = claims.acquire(claims.REGISTRY, c.condition, claims.from_source(c.source, c.condition),
                                   a.root_commit, names['native'])
            result['primary_claim'] = {'path': str(claim), **record(claim)};save()
            argv = ['--source-root', str(c.source), '--runtime', str(a.runtime.resolve(strict=True)), '--cache', str(a.cache.resolve(strict=True)),
                    '--protocol', str(c.protocol), '--data-root', str(c.data), '--output', str(native_out), '--archive-id', h.ARCHIVE,
                    '--expected-root-commit', a.root_commit, '--partition', 'all', '--case-id', native.PREFIX+a.condition_id,
                    '--wall-seconds', str(c.condition['execution_limits']['maximum_wall_seconds']),
                    '--memory-bytes', str(c.condition['execution_limits']['maximum_memory_bytes']),
                    '--main-condition', str(c.source/(runtime.b.OUTPUT+'conditions/'+a.condition_id+'.json')),
                    '--capacity-reservation', request['tickets'][names['native']], '--p7-primary-claim', str(claim)]
            result['native_started'] = True;save()
            with OwnedWorker(python=sys.executable, entry=c.source/(h.SCRIPTS+'Run-Server15NativeGate.py'), arguments=argv,
                    output=output/'native-owner', memory_bytes=2*runtime.GIB, maximum_processes=16,
                    maximum_wall_seconds=c.condition['execution_limits']['maximum_wall_seconds']+300) as job:
                closed, stop = monitor_worker(job, [output], c.data, handoff)
            result.update(native_owner=closed, native_owner_stop=stop);verify_closed(closed);save()
            need((native_out/'result.json').is_file(), 'native_terminal_missing_reservation_retained')
            path, pointer = seal_attempt(c.seal, c.data, native_out, 'native')
            ticket = h.read(request['tickets'][names['native']])
            result['native_quantity_commit'] = c.pool.commit_closed(ticket['token'], pointer['total_bytes'], pointer);save()
            need(stop is None and closed['returncode'] == 0, 'native_owner_failed_no_automatic_retry')
        native_path = c.data/'Seals'/names['native']/'pointer.archive.json'
        accepted = native_case(c, native_path, a.condition_id, a.root_commit)
        result['native_pointer'] = {'path': str(native_path), **record(native_path)};save()
        argv = ['--data-root', str(c.data), '--gate-pointer', str(native_path), '--archive-adapter', str(adapter),
                '--archive-adapter-sha256', record(adapter)['sha256'], '--output', str(analysis)]
        result['reader_started'] = True;save()
        with OwnedWorker(python=sys.executable, entry=c.source/(h.SCRIPTS+'Analyze-Server15RobustnessBatch.py'), arguments=argv,
                output=output/'reader-owner', memory_bytes=2*runtime.GIB, maximum_processes=8, maximum_wall_seconds=3600) as job:
            closed, stop = monitor_worker(job, [output, analysis], c.data)
        result.update(reader_owner=closed, reader_owner_stop=stop);verify_closed(closed);save()
        need((analysis/'result.json').is_file(), 'reader_terminal_missing_reservation_retained')
        path, pointer = seal_attempt(c.seal, c.data, analysis, 'analysis')
        ticket = h.read(request['tickets'][names['analysis']])
        result['reader_quantity_commit'] = c.pool.commit_analysis_closed(ticket['token'], pointer, closed)
        result['analysis_pointer'] = {'path': str(path), **record(path)};save()
        need(stop is None and closed['returncode'] == 0, 'reader_failed_without_native_replay')
        h.verified_pointer(c.data, path, c.seal, False)
        verify_reader(h.read(analysis/'result.json'), a.condition_id, a.root_commit, accepted['pointer'])
        need(native.recheck(c.source, c.data, c.recipe, c.condition, native.PREFIX+a.condition_id, c.seal) == parent,
             'parent_changed_during_engineering_pipeline')
        need(native_case(c, native_path, a.condition_id, a.root_commit)['pointer'] == accepted['pointer'], 'native_changed_during_reader')
        result['analysis_complete'] = True
    except Exception:
        result['error'] = traceback.format_exc()
    result['finished'] = True;save()
    return 0 if result['analysis_complete'] else 1


def run(a):
    c = context(a);names = layout(a.root_commit, a.condition_id, a.analysis_only, a.analysis_number)
    output = c.data/'Experiments'/names['pipeline']
    need(not output.exists() and not (c.data/'Experiments'/names['analysis']).exists() and
         not (c.data/'Seals'/names['pipeline']).exists(), 'fresh_pipeline_and_reader')
    if a.analysis_only:
        native_case(c, c.data/'Seals'/names['native']/'pointer.archive.json', a.condition_id, a.root_commit)
    else:
        need(a.runtime is not None and a.cache is not None and a.handoff_contract is not None, 'native_runtime_and_handoff_required')
        compute.ready(c.data, h.read(a.handoff_contract), c.seal)
        need(not (c.data/'NativeChecks'/names['native']).exists() and not (c.data/'Seals'/names['native']).exists(), 'no_native_retry')
    requests = allocation_requests(names, a.condition_id, a.root_commit, a.analysis_only)
    amount = sum(row['amount'] for row in requests)
    need(shutil.disk_usage(c.data).free >= runtime.limits()['minimum_free_bytes']+amount, 'physical_free_space')
    with c.pool.transaction() as db:
        quantities = c.pool.quantities(db)
    need(quantities['capacity_bytes']-quantities['committed_bytes']-quantities['reserved_bytes'] >= amount, 'quantity_capacity')
    tickets = c.pool.reserve_many(requests)
    output.mkdir()
    serialized = {key: str(value) if isinstance(value, Path) else value for key, value in vars(a).items()}
    request = {'kind': 'axone_robustness_engineering_worker_request', 'schema_version': 1,
               'arguments': serialized, 'tickets': {key: str(path) for key, path in tickets.items()},
               'owner_nonces': {row['attempt_id']: row['owner_nonce'] for row in requests}}
    request_path = output/'worker-request.json';request_path.write_bytes(runtime.b.encode(request))
    argv = ['--worker-request', str(request_path), '--worker-request-sha256', record(request_path)['sha256']]
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=argv, output=output/'pipeline-owner',
            memory_bytes=4*runtime.GIB, maximum_processes=32, maximum_wall_seconds=90600) as job:
        closed, stop = monitor_worker(job, [output], c.data)
    verify_closed(closed)
    value = h.read(output/'worker-result.json') if (output/'worker-result.json').exists() else {}
    complete = value.get('analysis_complete') is True and closed['returncode'] == 0 and stop is None
    result = {'kind': 'axone_robustness_engineering_pipeline', 'schema_version': 1, 'analysis_complete': complete,
              'case_id': a.condition_id, 'root_commit': a.root_commit, 'analysis_only': a.analysis_only,
              'owned_worker_result': closed, 'stop_reason': stop, 'worker_result': value,
              'scientific_matrix_complete': False, 'training_performed': False,
              'quantity_reservations': {key: str(path) for key, path in tickets.items()},
              'unresolved_reservations_are_retained_without_PID_or_age_release': True,
              'metadata_settlement_follows_verified_seal': True, 'finished': True}
    (output/'result.json').write_bytes(runtime.b.encode(result))
    path, pointer = seal_attempt(c.seal, c.data, output, 'analysis')
    ticket = h.read(tickets[names['pipeline']])
    settlement = c.pool.commit_analysis_closed(ticket['token'], pointer, closed)
    return dict(result, metadata_quantity_commit=settlement, pipeline_pointer=str(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker-request', type=Path);p.add_argument('--worker-request-sha256')
    for key in ('source-root', 'data-root', 'runtime', 'cache', 'protocol', 'handoff-contract'):
        p.add_argument('--'+key, type=Path)
    p.add_argument('--root-commit');p.add_argument('--condition-id')
    p.add_argument('--analysis-only', action='store_true');p.add_argument('--analysis-number', type=int, default=1)
    a = p.parse_args();sys.dont_write_bytecode = True
    need(os.name == 'nt' and __import__('socket').gethostname().upper() == 'AQUA3060', 'server15_only')
    os.environ['PATH'] = str(Path(runtime.GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    if a.worker_request is not None:return worker(a)
    need(a.source_root is not None and a.data_root is not None and a.protocol is not None, 'source_data_and_protocol')
    # This is the same preparation lock used by the P4 authoring/build owner.
    lock = nullcontext() if a.analysis_only else exclusive_dispatch(compute.CONTROL/'local-evaluation-admission-worker.lock')
    with lock:
        result = run(a)
    print(json.dumps({key: result.get(key) for key in ('analysis_complete', 'case_id', 'pipeline_pointer', 'metadata_quantity_commit')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
