"""One first-reference lifecycle: preflight, host slot, Native, seal, quantity, independent reader."""
import ast
from contextlib import redirect_stdout
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import unittest
import uuid

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\ae208e34')
OWN=C/'first-reference347-source-01';OUT=C/'first-reference347-owner-01'
TASK_OWNER=C/'first-reference347-task-owner-01'
ATTEMPT='first-reference7-ae208e34-n15-01';CASE='feedback_first_reference7_full'
ANALYSIS_ID=ATTEMPT+'-analysis347-01';ANALYSIS_CASE='feedback_first_reference7_reading'
NATIVE=D/'NativeChecks'/ATTEMPT;ANALYSIS=D/'Experiments'/ANALYSIS_ID
CLAIM=C/'first-reference7-native-claims-v1'/ATTEMPT/'claim.json'
POOL=C/'bound-runtime-control-primary-capacity-v1'
RUNTIME=D/'Runtime/ae208e34-first-reference7-projection-02'
BUILD_CACHE=Path(r'C:\Projects\nmsdk-axone-builds\ae208e34-axone-feedback-reference-release-01\CMakeCache.txt')
TOOLS=D/'Reviews/first-reference343-source-01/tools';ARCHIVE_TOOLS=D/'Reviews/first-reference345-source-01/tools'
GATE=TOOLS/'Run-Server15NativeGate.py';RECIPE=OWN/'diagnostic-contract.json'
POLICY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/first-reference7-lifecycle-v2/launch.json'
RECIPE_NAME='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/feedback-first-reference7-ae208e34-v2/diagnostic-contract.json'
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB=1024**3;MIB=1024**2
COMPILED_ROOT='ae208e3474da72f928e032abf939c2508440160b'
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SDK),str(SDK/PREFIX)]
import first_reference_lifecycle as lifecycle
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=MIB
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value,new=False):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=MIB
    if new:
        with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    else:
        temp=Path(path).with_name(Path(path).name+'.'+uuid.uuid4().hex+'.tmp');temp.write_bytes(raw)
        deadline=time.monotonic()+5
        while True:
            try:os.replace(temp,path);break
            except PermissionError as error:
                if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
                time.sleep(.025)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def bindings(import_packs=False):
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for row in own['files']:assert record(OWN/row['name'])=={k:row[k] for k in ('bytes','sha256')}
    if import_packs:
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
    assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
    for row in own['files']:
        assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==(OWN/row['name']).read_bytes()
        if row['name'].endswith('.py'):ast.parse((OWN/row['name']).read_bytes())
    assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    policy=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+POLICY))
    assert policy['kind']=='axone_first_reference7_lifecycle' and policy['attempt_id']==ATTEMPT and policy['case_id']==CASE
    assert policy['native_limits']==dict(memory_bytes=4*GIB,maximum_processes=8,maximum_wall_seconds=3600,maximum_primary_bytes=GIB)
    assert policy['outer_limits']==dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=4200)
    assert policy['controller_limits']==dict(memory_bytes=16*GIB,maximum_processes=64,maximum_wall_seconds=200000)
    assert policy['maximum_host_wait_seconds']==172800 and policy['automatic_native_retry_allowed'] is False
    assert policy['compiled_root_commit']==COMPILED_ROOT and policy['potential_units']=='arbitrary_model_units'
    assert policy['training_requested'] is False and policy['classification_requested'] is False and policy['full_P8_accepted'] is False
    assert len({row['snapshot_name'] for row in policy['foundations']})==len(policy['foundations'])==8
    assert record(RECIPE)==dict(bytes=6538,sha256='1a36c3d332b2d5a455c6835af92aac6ab485601a59ef4a8c241668d2800bfef9')
    assert git(CACHE/'Bin','show',own['bin_commit']+':'+RECIPE_NAME)==RECIPE.read_bytes()
    for row in policy['foundations']:
        assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
    assert record(POOL/'capability.json')==policy['capacity_capability_record']
    pool=DiskCapacity(POOL);assert Path(pool.capability['disk_root']).resolve()==D and pool.capability['storage_id']==policy['archive_id'] and pool.capability['volume_serial']=='CC129017'
    for path,workspace,root in ((GATE,PREFIX+'Run-Server15NativeGate.py','c21421f0c46e206d0c442114436d181c9b43bebe'),
        (TOOLS/'feedback_first_reference_runtime_contract.py',PREFIX+'feedback_first_reference_runtime_contract.py','c21421f0c46e206d0c442114436d181c9b43bebe'),
        (ARCHIVE_TOOLS/'feedback_first_reference_archive_v2.py',PREFIX+'feedback_first_reference_archive_v2.py',own['root_commit']),
        (ARCHIVE_TOOLS/'feedback_first_reference_reading.py',PREFIX+'feedback_first_reference_reading.py',own['root_commit'])):
        assert git(CACHE,'show',root+':'+workspace)==path.read_bytes()
    sys.path.insert(0,str(TOOLS));helper=load('first_reference347_runtime',TOOLS/'feedback_first_reference_runtime_contract.py')
    sealer=load('first_reference347_sealer',OWN/'Seal-Server15Attempt.py')
    sealer.root_identity(D,policy['archive_id'])
    return own,policy,pool,helper,sealer


def actual_admission(helper):
    return helper.admit_runtime(read(RECIPE),SDK,GATE,data=D,runtime=RUNTIME,cache=BUILD_CACHE,
        wall_seconds=3600,memory_bytes=4*GIB,partition='all',case_id=None)


def ledger(pool,attempt):
    with pool.transaction() as db:
        row=db.execute('SELECT * FROM allocations WHERE attempt_id=?',(attempt,)).fetchone()
        return None if row is None else dict(row)


def preflight():
    own,policy,pool,helper,sealer=bindings(True);before=source_closure(SDK)
    assert not NATIVE.exists() and not CLAIM.exists() and ledger(pool,ATTEMPT) is None
    tests=load('test_first_reference_lifecycle',OWN/'test_first_reference_lifecycle.py');stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
    (Path.cwd()/'source-tests.log').write_text(stream.getvalue(),encoding='utf-8')
    assert result.testsRun==15 and result.wasSuccessful() and not result.skipped
    admitted=actual_admission(helper)
    old='bank-targeted13-4429c5d8-01';pointer=read(D/'Seals'/old/'pointer.archive.json');ticket=read(D/'Reservations/MainDisk'/(old+'.json'))
    old_row=ledger(pool,old)
    checked=lifecycle.committed_allocation(old_row,ticket,pointer,expected_attempt=old,expected_case='targeted13',
        expected_root='4429c5d86a709e7a4d0b319f7756944dc9347958',ticket_record=record(D/'Reservations/MainDisk'/(old+'.json')))
    fixture=Path.cwd()/'analysis-terminal-fixture';fixture.mkdir();save(fixture/'result.json',dict(kind='axone_feedback_first_reference_independent_reading',analysis_complete=True),True)
    assert sealer.terminal(fixture,'analysis')['analysis_complete'] is True
    assert before==source_closure(SDK) and not NATIVE.exists() and not CLAIM.exists()
    save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,tests_run=15,failures=0,errors=0,skipped=0,
        actual_runtime_admitted=admitted,real_legacy_quantity_format=checked,legacy_models_repeated=False,source_unchanged=True),True)


def admit_before_claim():
    own,policy,pool,helper,sealer=bindings();admitted=actual_admission(helper)
    assert not NATIVE.exists() and not CLAIM.exists() and ledger(pool,ATTEMPT) is None
    assert memory()['available_physical_bytes']>=12*GIB and shutil.disk_usage(D).free>=64*GIB+GIB+64*MIB
    save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,actual_runtime_admitted=admitted),True)


def seal_native():
    own,policy,pool,helper,sealer=bindings();state=read(OUT/'result.json')
    assert state['native_job']['all_processes_closed'] is True
    shutil.copyfile(CLAIM,NATIVE/'first-native-claim.json')
    save(NATIVE/'execution-envelope.json',state['native_job'],True)
    for row in policy['foundations']:shutil.copyfile(row['path'],NATIVE/row['snapshot_name'])
    for path in (GATE,TOOLS/'feedback_first_reference_runtime_contract.py'):
        shutil.copyfile(path,NATIVE/('execution-source-'+path.name))
    with redirect_stdout(io.StringIO()):
        sealer.seal(SimpleNamespace(data_root=D,archive_id=policy['archive_id'],attempt=NATIVE,role='native',seal_id=ATTEMPT,maximum_bytes=GIB,maximum_files=10000))
        sealer.verify(SimpleNamespace(data_root=D,archive_id=policy['archive_id'],verify_pointer=D/'Seals'/ATTEMPT/'pointer.archive.json',maximum_bytes=GIB,maximum_files=10000))
    save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,pointer=record(D/'Seals'/ATTEMPT/'pointer.archive.json')),True)


def verified_seal(sealer,policy):
    path=D/'Seals'/ATTEMPT/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(data_root=D,archive_id=policy['archive_id'],verify_pointer=path,maximum_bytes=GIB,maximum_files=10000))
    return dict(full_archive_verified=True,pointer=record(path))


def independent_read():
    own,policy,pool,helper,sealer=bindings();ANALYSIS.mkdir(exist_ok=False)
    before=verified_seal(sealer,policy);pointer=read(D/'Seals'/ATTEMPT/'pointer.archive.json')
    sys.path.insert(0,str(ARCHIVE_TOOLS));reader=load('first_reference347_pure_reader',ARCHIVE_TOOLS/'feedback_first_reference_archive_v2.py')
    required=['first-native-claim.json','source-protocol.json','result.json','native-gate/result.json','native-gate/native.xml',
        'gate-specification.json','native-gate/specification.json','native-gate/process/result.json','native-gate/process/owned-process.json',
        'native-gate/process/capture-ready.json','native-gate/process/capture-ack.json','native-gate/process/limits-before-exec.json',
        'native-gate/process/limits-after.json','runtime.json','native-gate/runtime.json','resolved-compiler.json','runtime-files-before.json',
        'runtime-files-after.json','cohort-foundations-admission-before.json','cohort-foundations-admission-after.json',
        'native-gate/process/loaded-files.json','native-gate/process/boundary-loaded-files.json','native-gate/process/request.json']
    for test in reader.TESTS:
        prefix='native-gate/native/AxoneManagedTraining/'+test.split('.',1)[1]+'/'
        required.extend(prefix+name for name in ('feasibility.json','probe0.json','probe0.csv'))
    files={}
    for name in required:
        path=NATIVE/name;assert 0<path.stat().st_size<=MIB;files[name]=path.read_bytes()
    artifact=read(NATIVE/'artifact-admission.json')
    assert record(NATIVE/'artifact-admission.json')==dict(bytes=11630,sha256='f2578e1e94829127cfd270fae37106eb42a83f53297b48d45a4b2993d04c1184')
    claim_record=record(CLAIM);parsed=reader.read_capture(files,expected_claim_record=claim_record,artifact=artifact)
    ticket_path=D/'Reservations/MainDisk'/(ATTEMPT+'.json');ticket=read(ticket_path)
    quantity=lifecycle.committed_allocation(ledger(pool,ATTEMPT),ticket,pointer,expected_attempt=ATTEMPT,expected_case=CASE,
        expected_root=helper.ROOT,ticket_record=record(ticket_path))
    after=verified_seal(sealer,policy);result=lifecycle.attest_reading(parsed,before,after,quantity)
    result.update(kind='axone_feedback_first_reference_independent_reading',analysis_complete=True,
        native_pointer=dict(path=str(D/'Seals'/ATTEMPT/'pointer.archive.json'),**record(D/'Seals'/ATTEMPT/'pointer.archive.json')),
        producer_root=own['root_commit'],models_repeated=False,original_build_auxiliary_exit_times='unknown')
    save(ANALYSIS/'result.json',result,True)
    with redirect_stdout(io.StringIO()):
        sealer.seal(SimpleNamespace(data_root=D,archive_id=policy['archive_id'],attempt=ANALYSIS,role='analysis',seal_id=ANALYSIS_ID,maximum_bytes=64*MIB,maximum_files=1000))
        sealer.verify(SimpleNamespace(data_root=D,archive_id=policy['archive_id'],verify_pointer=D/'Seals'/ANALYSIS_ID/'pointer.archive.json',maximum_bytes=64*MIB,maximum_files=1000))
    save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,conditions=7,samples_read=4207,
        execution_attested=True,full_seal_verified=True,quantity_settlement_verified=True,result=record(ANALYSIS/'result.json')),True)


def phase(mode):
    state=dict(complete=False,models_executed=False)
    try:
        {'preflight':preflight,'admit':admit_before_claim,'seal':seal_native,'read':independent_read}[mode]()
        return 0
    except Exception:
        state['error']=traceback.format_exc();save(Path.cwd()/'verification.json',state);return 1


def controller():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];OUT.mkdir(exist_ok=False)
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);current=kernel.GetCurrentProcess;current.argtypes=[];current.restype=api.W.HANDLE
    state=dict(kind='axone_first_reference347_pipeline_owner',finished=False,complete=False,models_executed=False,
        pid=os.getpid(),process_identity=api.identity(current()),producer_root=own['root_commit'],phase='preflight',steps={})
    slot=None
    def update():save(OUT/'result.json',state)
    def run_phase(mode,wall=1800):
        output=D/'Reviews'/('first-reference347-'+mode+'-01')
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--phase',mode],output=output,
                memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=wall) as child:job=child.wait()
        state['steps'][mode]=dict(job=job,verification=dict(path=str(output/'verification.json'),**record(output/'verification.json')));update()
        assert natural(job) and read(output/'verification.json')['complete']
        return job
    update()
    try:
        run_phase('preflight');own,policy,pool,helper,sealer=bindings();state['phase']='waiting_for_host_slot';update();deadline=time.monotonic()+2*86400
        while slot is None:
            assert time.monotonic()<deadline,'host_slot_wait_limit_no_native_started'
            candidate=exclusive_dispatch(C/'local-evaluation-admission-worker.lock')
            try:candidate.__enter__();slot=candidate
            except OSError:time.sleep(2)
            if slot is not None and ((D/'Locks/native-worker.lock.group-active.json').exists() or
                    memory()['available_physical_bytes']<12*GIB):
                slot.__exit__(None,None,None);slot=None;time.sleep(2)
        assert not(D/'Locks/native-worker.lock.group-active.json').exists();run_phase('admit')
        assert not NATIVE.exists() and not CLAIM.exists() and not(D/'Seals'/ATTEMPT).exists()
        ticket_path=pool.reserve(ATTEMPT,CASE,helper.ROOT,GIB,uuid.uuid4().hex)
        admitted=pool.admit(ticket_path,case_id=CASE,root_commit=helper.ROOT,storage_id=policy['archive_id'],minimum_bytes=GIB)
        claim=dict(kind='axone_first_reference7_first_native_claim',schema_version=1,compiled_root_commit=helper.ROOT,
            execution_node='AQUA3060',attempt_id=ATTEMPT,expected_test_ids=read(RECIPE)['expected_test_ids'],selected_test_id=None,
            original_recipe_record=record(RECIPE),native_limits=dict(maximum_wall_seconds=3600,maximum_memory_bytes=4*GIB,maximum_primary_bytes=GIB),
            automatic_native_retry_allowed=False,training_requested=False,classification_requested=False,potential_units='arbitrary_model_units',
            created_utc_unix_ns=time.time_ns(),producer_root_commit=own['root_commit'],capacity_admission=admitted)
        CLAIM.parent.mkdir(parents=True,exist_ok=False);save(CLAIM,claim,True)
        state.update(phase='first_native7',models_executed=None,claim=dict(path=str(CLAIM),**record(CLAIM)));update()
        args=['--source-root',str(SDK),'--runtime',str(RUNTIME),'--cache',str(BUILD_CACHE),'--protocol',str(RECIPE),'--data-root',str(D),
            '--output',str(NATIVE),'--archive-id',policy['archive_id'],'--expected-root-commit',helper.ROOT,'--partition','all','--wall-seconds','3600','--memory-bytes',str(4*GIB)]
        stop=None
        with OwnedWorker(python=sys.executable,entry=GATE,arguments=args,output=D/'Reviews'/ATTEMPT,
                memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=4200) as child:
            while True:
                total=logs=count=0
                for path in NATIVE.rglob('*') if NATIVE.exists() else []:
                    if path.is_file():
                        size=path.stat().st_size;total+=size;count+=1
                        if path.suffix=='.log':logs+=size
                if total>=GIB-16*MIB or logs>=16*MIB or count>=10000 or shutil.disk_usage(D).free<64*GIB:stop='primary_budget'
                job=child.cancel() if stop else child.poll()
                if job is not None:break
                time.sleep(1)
        state.update(native_job=job,stop_reason=stop,phase='closed_native');update();assert job['all_processes_closed']
        run_phase('seal',3600);pointer=read(D/'Seals'/ATTEMPT/'pointer.archive.json')
        state['native_quantity_settlement']=pool.commit_closed(read(ticket_path)['token'],pointer['total_bytes'],pointer);update()
        closed=lifecycle.closed_execution(job,read(NATIVE/'result.json'),helper.ROOT,7);assert stop is None
        state.update(closed,models_executed=True,phase='independent_reading');update();slot.__exit__(None,None,None);slot=None
        analysis_ticket=pool.reserve(ANALYSIS_ID,ANALYSIS_CASE,helper.ROOT,64*MIB,uuid.uuid4().hex,purpose='analysis')
        reader_job=run_phase('read',3600);analysis_pointer=read(D/'Seals'/ANALYSIS_ID/'pointer.archive.json')
        state['analysis_quantity_settlement']=pool.commit_analysis_closed(read(analysis_ticket)['token'],analysis_pointer,reader_job)
        state.update(complete=True,phase='seven_first_references_sealed_read_accounted',analysis_result=dict(path=str(ANALYSIS/'result.json'),**record(ANALYSIS/'result.json')),
            classification_evaluated=False,training_attested=False,full_P8_accepted=False)
    except Exception:state['error']=traceback.format_exc();state['complete']=False
    finally:
        if slot is not None:slot.__exit__(None,None,None)
        state['finished']=True;update()
    return 0 if state['complete'] else 1


def main():
    if len(sys.argv)==3 and sys.argv[1]=='--phase':return phase(sys.argv[2])
    if sys.argv[1:]==['--controller']:return controller()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    TASK_OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_first_reference347_bounded_task_owner',finished=False,complete=False,models_executed_by_supervisor=False)
    save(TASK_OWNER/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--controller'],
                output=D/'Reviews/first-reference347-controller-job-01',memory_bytes=16*GIB,
                maximum_processes=64,maximum_wall_seconds=200000) as child:job=child.wait()
        state['owned_job']=job
        state['controller_result']=dict(path=str(OUT/'result.json'),**record(OUT/'result.json'))
        state['complete']=natural(job) and read(OUT/'result.json')['complete'] is True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(TASK_OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
