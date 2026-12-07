"""Frozen SDK control1+10 before science resumes; no implicit dispatch or retry."""
import argparse
import ctypes
import hashlib
import importlib.util
import io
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
from contextlib import redirect_stdout
from types import SimpleNamespace

C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
ROOT = '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
OWN = C / 'frozen-control298-source-01'
OUT = C / 'frozen-control298-owner-01'
EXECUTION = 'native-group-control-2d04abb4-execution-01'
ANALYSIS = 'native-group-control-2d04abb4-analysis-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path[:0] = [str(SDK), str(SDK / SCRIPTS)]
sys.dont_write_bytecode = True
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def need(value, reason):
    if not value: raise ValueError('shared_m4_controls_' + reason)


def read(path):
    path = Path(path); need(0 < path.stat().st_size <= 1024**2, 'metadata_size')
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f: return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode(); need(len(raw) <= 1024**2, 'output_size')
    Path(path).write_bytes(raw)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module); return module


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def configuration(root):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root),'configuration_root')
    return dict(kind='axone_frozen_m4_control_pipeline_launch',schema_version=1,driver_root_commit=root,
        compiled_root=ROOT,runtime_execution_allowed=True,source_qualification_required=True,
        closed_sequence_boundary_required=True,own_node_and_native_reservations_required=True,
        original_primary_matrix_repeated=False,physical_cases=11,parallel_workers=10,windows=99,
        maximum_pipeline_memory_bytes=24*1024**3,maximum_pipeline_wall_seconds=48000,maximum_pipeline_processes=64,
        maximum_execution_memory_bytes=20*1024**3,maximum_execution_wall_seconds=21600,
        maximum_analysis_memory_bytes=4*1024**3,maximum_analysis_wall_seconds=14400,
        maximum_processes=64,metadata_execution_bytes=2*1024**3,metadata_analysis_bytes=256*1024**2,
        required_execution_bin_commit='c05c71865c86c9f2ff9a67e947d44c0955a22d4b',
        required_execution_workspace='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-group-control-2d04abb4-v3/plan.json',
        execution_attempt=EXECUTION,analysis_attempt=ANALYSIS,full_P8_accepted=False)

def boundary(owner, ready, parents, expected_root):
    need(owner['kind'] == 'axone_reserved_native_sequence_owner' and owner['producer_root'] == expected_root and
        owner['finished'] is False and owner['complete'] is False and
        owner['phase'] == 'both_native_closed_original_poller_resume_pending', 'sequence_not_at_closed_boundary')
    need(set(owner['stages']) == {'shared216', 'targeted13'}, 'original_two_stages')
    for key, count in (('shared216', 216), ('targeted13', 13)):
        value = owner['stages'][key]
        need(value['expected_count'] == count and value['all_owned_processes_closed'] is True and
            value['sealed'] is True and value['quantity_settled'] is True, 'sequence_stage_not_closed_sealed_accounted')
    need(ready['producer_root'] == expected_root and ready['source_admission_verified'] is True and
        type(ready['pid']) is int and ready['pid'] > 0, 'sequence_ready_binding')
    need(len(parents) == 2, 'parent_inventory')
    for value, root in zip(parents, ('ce7def2ee29790f77d791f5d43e3da7780ab3fb6', '732244a2a3cb8c120225db88d2a6e19ebfb1a3d7')):
        need(value['root_commit'] == root and value['finished'] is True and value['native_owned_job']['all_processes_closed'] is True,
            'original175_or195_not_closed')


def validate_outer_envelope(request,identity,actual,limits,pid,sequence_pid,sequence_owner,expected_root,entry):
    need(request['memory_bytes']==24*1024**3 and request['maximum_processes']==64 and
        request['maximum_wall_seconds']==48000,'outer_declared_limits')
    need(set(limits)=={'flags','memory_bytes','maximum_processes','peak_job_memory_bytes'} and
        {k:limits[k] for k in ('flags','memory_bytes','maximum_processes')}==
        dict(flags=0x2000|0x200|0x8,memory_bytes=24*1024**3,maximum_processes=64),'outer_kernel_limits')
    need(request['entry']==entry and request['arguments']==['--sequence-owner',str(sequence_owner),'--expected-sequence-root',expected_root],
        'outer_exact_entry_and_arguments')
    need(type(sequence_pid) is int and sequence_pid>0 and request['parent_pid']==sequence_pid,'outer_actual_sequence_parent')
    need(identity['pid']==pid and identity['creation_filetime']==actual['creation_filetime'] and
        Path(identity['executable'])==Path(actual['executable']) and Path(request['python']['path'])==Path(actual['executable']),
        'outer_process_identity')
    need(request['job_name']==identity['job_name'] and re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}',request['job_name']),
        'outer_job_binding')


def require_outer_envelope(sequence_owner,expected_root,sequence_pid):
    directory=Path.cwd().resolve()
    need(directory==D/'Reviews/frozen-control298-run-01','outer_fixed_output')
    request=read(directory/'request.json');identity=read(directory/'owned-process.json')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    process=opening(0x101000,False,os.getpid());api.check(process)
    open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    job=None
    try:
        job=open_job(4,False,identity['job_name']);api.check(job)
        actual=api.identity(process);limits=api.limits(job);belongs=api.W.BOOL()
        api.check(api.in_job(process,job,ctypes.byref(belongs)));need(bool(belongs.value),'outer_kernel_membership')
        validate_outer_envelope(request,identity,actual,limits,os.getpid(),sequence_pid,sequence_owner,expected_root,
            dict(path=str(Path(__file__).resolve()),**record(__file__)))
    finally:
        if job:api.close(job)
        api.close(process)
    return dict(job_name=identity['job_name'],pid=os.getpid(),identity=actual,parent_pid=sequence_pid,
        actual_limits=limits,maximum_wall_seconds=48000,caller_kernel_job_membership_verified=True)


def execution_context():
    path=D/'Reviews/frozen-control297-source-02/source'/SCRIPTS/'frozen_m4_control_execution.py'
    expected=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
        '00cd3d87431e65f5dea44a0d049d540979ae4dcc:'+SCRIPTS+'frozen_m4_control_execution.py'],creationflags=0x08000000)
    need(expected==path.read_bytes(),'qualified_execution_module')
    module=load('pipeline298_execution',path)
    return module,module.context()


def preflight():
    need(socket.gethostname().upper()=='AQUA3060','server15_only')
    old=load('pipeline298_original_context',C/'native-sequence288-source-01/run-native-sequence-288.py')
    _,_,_,_,node,_=old.contexts()
    model=load('pipeline298_closed_artifacts',D/'Reviews/shared-m4-gate291-source-01/source'/SCRIPTS/'shared_m4_runtime_contract.py')
    admitted=model.artifacts(SDK,data=D,runtime=D/'Runtime'/model.PROJECTION_NAME,
        cache=Path(r'C:\Projects\nmsdk-axone-builds')/model.BUILD_NAME/'CMakeCache.txt',
        tools_root=D/'Reviews/shared-m4-gate291-source-01/source')
    execution,ctx=execution_context();plan=ctx['plan'];protocol=ctx['recipe']
    need(plan['parallel_workers']==10 and plan['windows_per_case']==9 and plan['frequency_hz']==20000 and
        plan['end_tick']==30000 and protocol['execution_limits']['maximum_memory_bytes']==1024**3,
        'preserved_physical_control')
    policy=protocol['capacity_policy'];pool=DiskCapacity(policy['registry_directory'])
    need(record(pool.directory/'capability.json')==policy['capability_record'],'control_capacity_policy')
    with pool.transaction() as db:quantities=pool.quantities(db)
    needed=35*1024**3+256*1024**2
    need(quantities['capacity_bytes']-quantities['reserved_bytes']-quantities['committed_bytes']>=needed,'control_quantity_capacity')
    need(shutil.disk_usage(D).free>=64*1024**3+needed+16*1024**3,'control_disk_capacity')
    for suffix in ('s0',*['p'+str(i) for i in range(10)]):
        attempt='ngc-2d04abb4-'+suffix+'-01'
        for role in ('NativeChecks','Seals'):need(not(D/role/attempt).exists(),'started_control_never_repeated')
        need(not(D/'Reservations/MainDisk'/(attempt+'.json')).exists(),'control_ticket_retained')
        need(not(D/'Runtime'/('ngc-2d04abb4-'+suffix)).exists(),'control_runtime_fresh')
        need(not(D/'Experiments'/('ngc-2d04abb4-'+suffix+'-analysis-01')).exists(),'individual_analysis_fresh')
    for name in (EXECUTION,ANALYSIS):
        for role in ('Experiments','Seals'):need(not(D/role/name).exists(),'whole_control_not_retried')
        need(not(D/'Reservations/MainDisk'/(name+'.json')).exists(),'metadata_ticket_fresh')
    need(not(D/'GroupWorkers/ngc-2d04abb4-01').exists(),'control_group_fresh')
    need(not(C/'peer-main-queue236-node-n15-02').exists(),'original_poller_not_resumed')
    seal=load('pipeline298_archive',SDK/SCRIPTS/'Seal-Server15Attempt.py')
    baseline=D/plan['baseline_pointer_relative']
    need(read(baseline)['manifest']['sha256']==plan['baseline_manifest_sha256'],'frozen_control_baseline')
    with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=baseline,maximum_bytes=16*1024**3,maximum_files=100000))
    return dict(compiled_root=ROOT,execution_root=ctx['root'],plan=ctx['plan_record'],external_protocol=execution.g.PROTOCOL_RECORD,
        baseline=record(baseline),quantities=quantities,runtime_files=len(admitted['runtime_files']),models_executed=False),node,seal,pool

def execute(sequence_owner, expected_root):
    manifest = read(OWN / 'source.json')
    published = subprocess.check_output([str(GIT), '-C', r'C:\Projects\nmsdk-axone-timelearner', 'show',
        manifest['root_commit'] + ':' + SCRIPTS + 'frozen_m4_control_pipeline.py'], creationflags=0x08000000)
    need(published == Path(__file__).read_bytes(), 'published_driver')
    qualified_path = D / 'Reviews/frozen-control298-source-01/verification.json'
    q, qo = read(qualified_path), read(C / 'frozen-control298-source-owner-01/result.json')
    need(q['finished'] and q['complete'] and q['producer_root'] == manifest['root_commit'] and
        qo['finished'] and qo['complete'] and natural(qo['owned_job']) and
        qo['verification'] == dict(path=str(qualified_path), **record(qualified_path)), 'qualified_driver')
    publication = read(OWN / 'publication.json')
    raw = subprocess.check_output([str(GIT), '-C', r'C:\Projects\nmsdk-axone-timelearner\Bin', 'show',
        publication['bin_commit'] + ':' + publication['workspace_path']], creationflags=0x08000000)
    need(json.loads(raw) == configuration(manifest['root_commit']) and
        dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == publication['record'], 'published_control_configuration')
    need(not OUT.exists(), 'fresh_owner'); OUT.mkdir()
    state = dict(kind='axone_shared_m4_physical_control_pipeline', finished=False, complete=False, models_executed=None,
        source_root=manifest['root_commit'], compiled_root=ROOT, original_native_repeated=False,
        safe_to_resume_original_science=False, all_owned_jobs_closed=True)
    api = _Windows(); handle = None; reservation = None
    def update(): save(OUT / 'result.json', state)
    update()
    try:
        owner, ready = read(sequence_owner), read(Path(sequence_owner).parent / 'ready.json')
        parents = [read(C / n) for n in ('private-peer175266-native-owner-01/result.json', 'interleaved195270-native-owner-02/result.json')]
        boundary(owner, ready, parents, expected_root)
        state['outer_envelope']=require_outer_envelope(sequence_owner,expected_root,ready['pid']);update()
        kernel = ctypes.WinDLL('kernel32', use_last_error=True); opening = kernel.OpenProcess
        opening.argtypes = [api.W.DWORD, api.W.BOOL, api.W.DWORD]; opening.restype = api.W.HANDLE
        handle = opening(0x101000, False, ready['pid']); need(handle and api.running(handle) and api.identity(handle) == ready['identity'], 'sequence_parent_identity')
        owner_record = record(sequence_owner); pre, node, seal, pool = preflight(); state['preflight'] = pre; update()
        reservation = node.StoppedNodeReservation(); reservation.__enter__()
        with exclusive_dispatch(C / 'local-evaluation-admission-worker.lock'):
            need(not (D / 'Locks/native-worker.lock.group-active.json').exists(), 'unresolved_native_group')
            for key, attempt in (('shared216', 'shared-training-foundations216-3fad7436-01'), ('targeted13', 'bank-targeted13-4429c5d8-01')):
                need(read(D / 'Reviews' / attempt / 'result.json') == owner['stages'][key]['native_owned_job'], 'actual_sequence_owned_job')
                with redirect_stdout(io.StringIO()):
                    seal.verify(SimpleNamespace(data_root=D, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                        verify_pointer=D / 'Seals' / attempt / 'pointer.archive.json', maximum_bytes=8 * 1024**3, maximum_files=1000000))
            tickets = {}
            for name, amount in ((EXECUTION, 2 * 1024**3), (ANALYSIS, 256 * 1024**2)):
                tickets[name] = pool.reserve(name, 'shared_m4_runtime_controls', ROOT, amount, os.urandom(16).hex(), purpose='analysis')
            for phase in ('execution', 'analysis'):
                reservation.check(scheduler=True)
                need(api.running(handle) and record(sequence_owner) == owner_record, 'sequence_changed_during_controls')
                if phase == 'execution':
                    execution,ctx=execution_context()
                    entry=Path(execution.__file__).with_name('Run-Server15FrozenM4Controls.py')
                    arguments=['--sequence-owner',str(sequence_owner),'--expected-sequence-root',expected_root]
                    name, limit, seconds = EXECUTION, 20 * 1024**3, 21600
                else:
                    entry = SDK / (SCRIPTS + 'Analyze-Server15NativeGroupControl.py')
                    adapter = SDK / (SCRIPTS + 'Seal-Server15Attempt.py')
                    arguments = ['--data-root', str(D), '--execution-pointer', str(D / 'Seals' / EXECUTION / 'pointer.archive.json'),
                        '--archive-adapter', str(adapter), '--archive-adapter-sha256', record(adapter)['sha256'], '--output', str(D / 'Experiments' / ANALYSIS)]
                    name, limit, seconds = ANALYSIS, 4 * 1024**3, 14400
                state.update(phase=phase, all_owned_jobs_closed=False); update()
                with OwnedWorker(python=sys.executable, entry=entry, arguments=arguments, output=D / 'Reviews' / ('controls298-' + phase + '-01'),
                    memory_bytes=limit, maximum_processes=64, maximum_wall_seconds=seconds) as owned:
                    while True:
                        job = owned.poll()
                        if job is not None: break
                        if not api.running(handle) or record(sequence_owner) != owner_record: job = owned.cancel(); break
                        time.sleep(1)
                state[phase + '_job'] = job; state['all_owned_jobs_closed'] = job['all_processes_closed']; update()
                need(job['all_processes_closed'], 'control_job_closure')
                with redirect_stdout(io.StringIO()):
                    seal.seal(SimpleNamespace(data_root=D, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                        attempt=D / 'Experiments' / name, role='analysis', seal_id=name,
                        maximum_bytes=2 * 1024**3 if phase == 'execution' else 256 * 1024**2, maximum_files=100000))
                    pointer = D / 'Seals' / name / 'pointer.archive.json'
                    seal.verify(SimpleNamespace(data_root=D, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154', verify_pointer=pointer,
                        maximum_bytes=2 * 1024**3 if phase == 'execution' else 256 * 1024**2, maximum_files=100000))
                settled = pool.commit_analysis_closed(read(tickets[name])['token'], read(pointer), job)
                state[phase + '_closure'] = dict(pointer=record(pointer), quantity=settled); update()
                need(natural(job) and read(pointer)['status']['analysis_complete'] is True, 'control_phase_negative_no_model_retry')
            from Scripts.StructTrain.AxoneTimeLearner.main_group_admission import verify_control
            with redirect_stdout(io.StringIO()):
                state['physical_control_admission'] = verify_control(D, SDK, ROOT, seal, D / 'Seals' / ANALYSIS / 'pointer.archive.json')
            state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    finally:
        if reservation is not None:
            try:
                reservation.check(scheduler=True)
                state['safe_to_resume_original_science'] = state['all_owned_jobs_closed'] and not (D / 'Locks/native-worker.lock.group-active.json').exists()
            except Exception: state['reservation_error'] = traceback.format_exc()
            reservation.__exit__(None, None, None)
        if handle: api.close(handle)
        state['finished'] = True; update()
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sequence-owner', type=Path, required=True)
    parser.add_argument('--expected-sequence-root', required=True)
    args = parser.parse_args()
    raise SystemExit(execute(args.sequence_owner.resolve(strict=True), args.expected_sequence_root))
