"""One permanent P8 growth claim, owned Native, and independently owned reader."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import arbor_growth_runtime as r
from run_arbor_transfer_case import exclusive_dispatch,supervise_reader,tree_bytes
from main_capacity import DiskCapacity,record
from windows_owned_worker import OwnedWorker

h = r.h
KIND = 'axone_trained_arbor_growth_dispatch'
CLAIM = 'axone_trained_arbor_growth_primary_claim'
GIB = 1024**3
META = 128*1024**2


def need(value, reason):
    if not value:raise ValueError('growth_dispatch_'+reason)


def encoded(value):return r.design.transfer.encoded(value)


def physical_parents(c, parents):
    need(set(parents) == set(c['training_bindings']) == set(c['transfer_bindings']) and len(parents) == 10,
         'all_ten_actual_parent_models')
    result = {}
    for case,raw in parents.items():
        arbor = json.loads(raw['arbor_raw']);receivers = arbor['bindings']['receivers']
        need(len(receivers) == 1, 'single_receiver_donor')
        result[case] = dict(tree=r.audit.canonical(r.audit.tree_model(arbor)),
            receiver=r.audit.canonical(r.audit.receiver_model(arbor,receivers[0])),
            images=arbor['image_definitions_sha256'],
            original_training=c['training_bindings'][case]['native_pointer']['manifest_sha256'])
    return result


def identity(c, parents):
    """Physical parent identities and scientific design, without paths or root."""
    case = c['id'];need(case in r.design.transfer.ids() and set(parents) ==
        {f"span{c['span_ms']}_"+m for m in r.design.transfer.METHODS}, 'claim_parent_inventory')
    need(c['donor_ids'] == r.design.donor_ids(case) and all(set(row) == {'tree','receiver','images','original_training'} and
        all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in row.values()) for row in parents.values()), 'claim_parent_fingerprints')
    value = dict(protocol_id=r.PROTOCOL,condition_id=case,parents=parents,donor_order=c['donor_ids'],
        source_binary64=[struct.pack('!d',float(v)).hex() for v in c['source_isi_s']],
        source_ticks=[int(v) for v in c['expected_source_ticks']],frequency_hz=int(c['frequency_hz']),
        attachment_segment=int(c['attachment_segment']),attachment_section_policy=c['attachment_section_policy'],
        receiver_checkpoints=[int(v) for v in c['receiver_checkpoints']],
        rollback_before_each_attachment=c['rollback_before_each_attachment'],
        retention_after_every_attachment=c['retention_after_every_attachment'],
        cold_replay_at_each_checkpoint=c['cold_replay_at_each_checkpoint'],
        measurement_schedule=r.audit.schedule())
    raw = json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(),json.loads(raw)


def attempt(key):
    need(type(key) is str and re.fullmatch('[0-9a-f]{64}',key), 'claim_key')
    return 'agx-'+key[:24]+'-01'


def private(path):
    path = Path(path);need(not path.is_symlink() and not path.is_junction(), 'claim_reparse_point')
    return path.resolve(strict=True)


def acquire(directory, key, value, root):
    need(re.fullmatch('[0-9a-f]{40}',root) is not None, 'claim_source_root')
    directory = private(directory);target = directory/key
    try:target.mkdir()
    except FileExistsError as error:raise ValueError('growth_dispatch_primary_already_claimed_no_replay') from error
    claim = dict(kind=CLAIM,schema_version=1,key=key,primary_identity=value,root_commit=root,
        attempt_id=attempt(key),owner_pid=os.getpid(),expiry_releases_claim=False,metadata_change_releases_claim=False)
    with (target/'claim.json').open('xb') as f:f.write(encoded(claim));f.flush();os.fsync(f.fileno())
    return target/'claim.json'


def existing(directory, key, value, root):
    path = private(private(directory)/key/'claim.json');claim = h.read(path)
    need(claim.get('kind') == CLAIM and claim.get('schema_version') == 1 and claim.get('key') == key and
         claim.get('primary_identity') == value and claim.get('root_commit') == root and claim.get('attempt_id') == attempt(key) and
         claim.get('expiry_releases_claim') is False and claim.get('metadata_change_releases_claim') is False, 'original_permanent_claim')
    return path,claim


def admit_native(c, parents, root, output):
    """NativeGate calls this once, before starting its actual Native process."""
    key,value = identity(c,physical_parents(c,parents));path,claim = existing(r.CLAIMS,key,value,root)
    need(Path(output).name == attempt(key), 'native_claim_attempt')
    consumption = dict(kind='axone_growth_claim_consumption',schema_version=1,key=key,root_commit=root,
        attempt_id=attempt(key),native_execution_attested=False)
    with (path.parent/'native-admitted.json').open('xb') as f:f.write(encoded(consumption));f.flush();os.fsync(f.fileno())
    proof = dict(claim=claim,consumption=consumption)
    with (Path(output)/'growth-primary-claim.json').open('xb') as f:f.write(encoded(proof))
    return proof


def archived_claim(gate, c, parents, root):
    key,value = identity(c,physical_parents(c,parents));proof = h.read(gate/'growth-primary-claim.json')
    claim,use = proof['claim'],proof['consumption']
    need(claim.get('kind') == CLAIM and claim.get('schema_version') == 1 and claim.get('key') == key and
         claim.get('primary_identity') == value and claim.get('root_commit') == root and
         claim.get('attempt_id') == gate.name == attempt(key) and claim.get('expiry_releases_claim') is False and
         claim.get('metadata_change_releases_claim') is False and use == dict(kind='axone_growth_claim_consumption',schema_version=1,
            key=key,root_commit=root,attempt_id=attempt(key),native_execution_attested=False), 'archived_permanent_claim')
    return dict(key=key,actual_native_attested_by_claim=False,live_registry_reopened=False)


def require_idle(rows=None):
    if rows is None:
        ps = '@(Get-CimInstance Win32_Process | Select-Object ProcessId,Name) | ConvertTo-Json -Compress'
        p = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,timeout=30)
        need(p.returncode == 0, 'actual_process_inventory');rows = json.loads(p.stdout)
    blocked = [v for v in rows if v['Name'].lower() in {'test_pulselib_storagecomponents.exe','neuromodelerconsole.exe',
        'cl.exe','link.exe','msbuild.exe','cmake.exe','ninja.exe'}]
    need(not blocked, 'active_model_or_build');return rows


def context(a):
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit), 'server_and_root')
    source = a.source_root.resolve(strict=True)
    need(source == Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8] and
         (source/h.SCRIPTS/Path(__file__).name).read_bytes() == Path(__file__).read_bytes(), 'published_frozen_dispatcher')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(source)['root']['head'] == a.root_commit, 'exact_clean_source')
    index = h.read(source/(r.design.RUNTIME+'conditions.json'))
    need(index['runtime_execution_allowed'] is True and index['protocol_id'] == r.PROTOCOL and
         set(index['configurations']) == set(index['bound_condition_ids']) == set(r.design.transfer.ids()) and
         a.condition_id in index['configurations'], 'complete_fifty_bound_cases')
    ref = index['configurations'][a.condition_id];need(r.design.transfer.source_record(source,ref['workspace_path']) == ref, 'bound_condition_bytes')
    c = h.read(source/ref['workspace_path']);r.configuration(source,c)
    seal = h.load('growth_case_seal',source/(h.SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_ = seal.root_identity(a.data_root,h.ARCHIVE)
    actual = r.recheck(source,source,a.root_commit,data,c,seal)
    protocol = h.read(source/(r.BASE+'protocols/'+r.PROTOCOL+'.json'))
    need(protocol['kind'] == 'axone_trained_arbor_growth_contract' and protocol['runtime_execution_allowed'] is True and
         protocol['full_matrix_execution_allowed'] is False and protocol['one_guarded_condition_per_process_required'] is True and
         protocol['bound_condition_ids'] == sorted(index['configurations']), 'one_declared_growth_case')
    pool = DiskCapacity(c['capacity_policy']['registry_directory'])
    need(record(pool.directory/'capability.json') == c['capacity_policy']['capability_record'] and
         pool.capability['storage_id'] == h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
         Path(pool.capability['disk_root']).resolve(strict=True) == data, 'quantity_registry')
    key,ident = identity(c,physical_parents(c,actual['parents']))
    return SimpleNamespace(source=source,data=data,config=c,config_ref=ref,seal=seal,pool=pool,key=key,identity=ident)


def reader_result(proof, case, root, native):
    need(proof.get('kind') == 'axone_trained_arbor_growth_analysis' and proof.get('analysis_complete') is True and
         proof.get('native_execution_verified') is True and proof.get('parent_provenance_verified') is True and
         proof.get('condition_id') == case and proof.get('windows') == 36 and proof.get('samples') == 1080036 and
         proof.get('receiver_windows') == 287 and proof.get('receiver_samples') == 8610287 and
         proof.get('native_manifest_sha256') == native['manifest']['sha256'] and
         proof.get('source_closure',{}).get('root',{}).get('head') == root and
         proof.get('models_executed') is False and proof.get('classification_evaluated') is False and
         len(proof.get('mutation_checks',[])) == 6 and all(v.get('rejected') is True for v in proof['mutation_checks']),
         'independent_complete_growth_readback')


def supervise(entry, args, folder, x, paths, memory, wall, processes=16):
    policy = dict(x.config['dispatch_limits'],analysis_job_memory_bytes=memory,analysis_job_wall_seconds=wall,
                  analysis_job_maximum_processes=processes)
    value = supervise_reader(python=sys.executable,entry=entry,arguments=args,output=folder,metadata_paths=paths,
        policy=policy,minimum_free_bytes=x.config['execution_limits']['minimum_free_bytes'])
    closed = value['worker'];need(closed['all_processes_closed'] is True, 'unknown_worker_closure')
    return value


def seal_output(x, folder, role):
    from contextlib import redirect_stdout
    import io
    with redirect_stdout(io.StringIO()):
        x.seal.seal(SimpleNamespace(data_root=x.data,archive_id=h.ARCHIVE,attempt=folder,role=role,seal_id=folder.name,
            maximum_bytes=10*GIB if role == 'native' else META,maximum_files=1000000))
    path = x.data/'Seals'/folder.name/'pointer.archive.json'
    return path,h.verified_pointer(x.data,path,x.seal,role == 'native')


def worker(a):
    raw = a.worker_request.read_bytes();need(hashlib.sha256(raw).hexdigest() == a.request_sha256, 'immutable_worker_request')
    request = json.loads(raw);need(request['kind'] == 'axone_growth_dispatch_request' and request['schema_version'] == 1, 'worker_request_kind')
    args = SimpleNamespace(**request['arguments'])
    for key in ('source_root','data_root','runtime','cache','native_pointer'):
        if getattr(args,key) is not None:setattr(args,key,Path(getattr(args,key)))
    x = context(args);base = attempt(x.key);out = x.data/'Experiments'/f'{base}-pipeline-{args.analysis_number:02d}'
    need(a.worker_request.resolve(strict=True) == out/'request.json', 'worker_request_location')
    existing(r.CLAIMS,x.key,x.identity,args.root_commit)
    state = dict(kind=KIND,schema_version=1,analysis_complete=False,complete=False,root_commit=args.root_commit,
        condition_id=args.condition_id,analysis_only=args.analysis_only,native_replayed=False,scientific_matrix_complete=False)
    try:
        native_path = x.data/'Seals'/base/'pointer.archive.json'
        if not args.analysis_only:
            need(not (x.data/'NativeChecks'/base).exists() and not native_path.exists(), 'no_native_retry')
            require_idle();limits = x.config['execution_limits']
            argv = ['--source-root',str(x.source),'--data-root',str(x.data),'--runtime',str(args.runtime),'--cache',str(args.cache),
                '--protocol',str(x.source/(r.BASE+'protocols/'+r.PROTOCOL+'.json')),'--archive-id',h.ARCHIVE,
                '--expected-root-commit',args.root_commit,'--partition','all','--case-id',r.TEST_PREFIX+args.condition_id,
                '--main-condition',str(x.source/x.config_ref['workspace_path']),'--output',str(x.data/'NativeChecks'/base),
                '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
                '--capacity-reservation',request['tickets'][base]]
            owned = supervise(x.source/h.SCRIPTS/'Run-Server15NativeGate.py',argv,out/'native-owner',x,[out],9*GIB,18000)
            native_path,native = seal_output(x,x.data/'NativeChecks'/base,'native')
            ticket = h.read(request['tickets'][base]);settled = x.pool.commit_closed(ticket['token'],native['total_bytes'],native)
            need(not settled['exceeded_reservation'] and not settled['over_capacity'], 'native_quantity_exceeded')
            need(owned['worker']['returncode'] == 0 and owned['stop_reason'] is None and native['status']['native_checks_passed'] is True,
                 'closed_native_failure_no_replay')
        else:need(args.native_pointer.resolve(strict=True) == native_path, 'reader_only_native_identity')
        native = h.verified_pointer(x.data,native_path,x.seal,True)
        gate = h.member(x.data,native['attempt_relative'])
        need(h.read(gate/'result.json')['selected_test_id'] == r.TEST_PREFIX+args.condition_id and
             h.read(gate/'runtime.json')['source_closure']['root']['head'] == args.root_commit, 'actual_native_case_and_root')
        analysis_id = base+f'-analysis-{args.analysis_number:02d}';analysis = x.data/'Experiments'/analysis_id
        adapter = x.source/h.SCRIPTS/'Seal-Server15Attempt.py'
        argv = ['--data-root',str(x.data),'--native-pointer',str(native_path),'--archive-adapter',str(adapter),
            '--archive-adapter-sha256',record(adapter)['sha256'],'--output',str(analysis)]
        owned = supervise(x.source/h.SCRIPTS/'analyze_arbor_growth.py',argv,out/'reader-owner',x,[out,analysis],8*GIB,14400)
        path,pointer = seal_output(x,analysis,'analysis');ticket = h.read(request['tickets'][analysis_id])
        settled = x.pool.commit_analysis_closed(ticket['token'],pointer,owned['worker'])
        need(not settled['exceeded_reservation'] and not settled['over_capacity'], 'reader_quantity_exceeded')
        need(owned['worker']['returncode'] == 0 and owned['stop_reason'] is None, 'reader_failed_native_retained')
        proof = h.read(analysis/'result.json');reader_result(proof,args.condition_id,args.root_commit,native)
        state.update(analysis_complete=True,complete=True,analysis_pointer=dict(path=str(path),**record(path)))
    except Exception as error:state['error'] = str(error)
    (out/'worker-result.json').write_bytes(encoded(state))
    return 0 if state['complete'] else 1


def execute(a):
    need(type(a.analysis_number) is int and ((a.analysis_only and 2 <= a.analysis_number <= 99) or
         (not a.analysis_only and a.analysis_number == 1)), 'explicit_reader_recovery_number')
    x = context(a);require_idle();base = attempt(x.key);name = base+f'-pipeline-{a.analysis_number:02d}'
    out = x.data/'Experiments'/name;analysis = base+f'-analysis-{a.analysis_number:02d}'
    for path in [out,x.data/'Experiments'/analysis,x.data/'Seals'/analysis,x.data/'Seals'/name]:need(not path.exists(), 'fresh_outputs')
    if a.analysis_only:
        need(a.native_pointer is not None, 'reader_only_requires_original_native')
        existing(r.CLAIMS,x.key,x.identity,a.root_commit)
        h.verified_pointer(x.data,a.native_pointer,x.seal,True)
    else:
        need(a.runtime is not None and a.cache is not None and a.native_pointer is None and
             not (r.CLAIMS/x.key).exists() and not (x.data/'NativeChecks'/base).exists(), 'unused_primary_required')
        a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
        need(a.runtime.is_dir() and a.cache.is_file() and
             all((a.runtime/name).is_file() for name in ('Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.ini','Qt5Core.dll')),
             'complete_runtime_before_claim')
    rows = [dict(attempt_id=k,case_id=case,root_commit=a.root_commit,amount=amount,purpose=purpose,
        owner_nonce=str(uuid.uuid4())) for k,case,amount,purpose in [(name,a.condition_id+'_pipeline',META,'analysis'),
            (analysis,a.condition_id+'_reader',META,'analysis')]+([] if a.analysis_only else [(base,a.condition_id,9*GIB,'native')])]
    need(shutil.disk_usage(x.data).free >= 64*GIB+sum(v['amount'] for v in rows), 'free_disk_and_new_outputs')
    tickets = x.pool.reserve_many(rows)
    if not a.analysis_only:r.CLAIMS.mkdir(exist_ok=True);acquire(r.CLAIMS,x.key,x.identity,a.root_commit)
    out.mkdir();request = dict(kind='axone_growth_dispatch_request',schema_version=1,
        arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},tickets={k:str(v) for k,v in tickets.items()})
    path = out/'request.json';path.write_bytes(encoded(request))
    owned = supervise(Path(__file__),['--worker-request',str(path),'--request-sha256',record(path)['sha256']],
        out/'pipeline-owner',x,[out,x.data/'Experiments'/analysis],10*GIB,36000,32)
    state = h.read(out/'worker-result.json') if (out/'worker-result.json').is_file() else {}
    complete = state.get('complete') is True and owned['worker']['returncode'] == 0 and owned['stop_reason'] is None
    state.update(kind=KIND,schema_version=1,analysis_complete=complete,complete=complete,owned_pipeline=owned,
        scientific_matrix_complete=False,native_replayed=False)
    (out/'result.json').write_bytes(encoded(state));path,pointer = seal_output(x,out,'analysis')
    ticket = h.read(tickets[name]);settled = x.pool.commit_analysis_closed(ticket['token'],pointer,owned['worker'])
    need(not settled['exceeded_reservation'] and not settled['over_capacity'], 'pipeline_quantity_exceeded')
    return state


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('source-root','data-root','runtime','cache','native-pointer','worker-request'):p.add_argument('--'+k,type=Path)
    p.add_argument('--root-commit');p.add_argument('--condition-id');p.add_argument('--request-sha256')
    p.add_argument('--analysis-only',action='store_true');p.add_argument('--analysis-number',type=int,default=1);a = p.parse_args()
    sys.dont_write_bytecode = True
    os.environ['PATH'] = str(Path(r.t.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    if a.worker_request is not None:return worker(a)
    need(all(getattr(a,k) is not None for k in ('source_root','data_root','root_commit','condition_id')), 'complete_arguments')
    with exclusive_dispatch(r.CONTROL/'local-evaluation-admission-worker.lock'):result = execute(a)
    print(json.dumps({k:result.get(k) for k in ('complete','condition_id','error')}));return 0 if result['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
