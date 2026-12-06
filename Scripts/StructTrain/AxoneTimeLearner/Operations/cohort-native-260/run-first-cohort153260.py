"""Wait for the real full build, admit its artifacts, then run one full153 gate."""
import ctypes,hashlib,importlib.util,io,json,os,shutil,socket,subprocess,sys,time,traceback,uuid
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\1d437b4b');ROOT='1d437b4b11aa0d069bc42c2a471318b0a0160761'
OWN=CTL/'cohort-foundations260-native-source-01';OUT=CTL/'cohort-foundations260-native-owner-01'
QUAL=CTL/'cohort-foundations260-source-qualification-01';SOURCE=QUAL/'source'
GATE=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'
PROTOCOL=OWN/'protocol.json';ATTEMPT='cohort-foundations153-1d437b4b-01';NATIVE=DATA/'NativeChecks'/ATTEMPT
RUNTIME=DATA/'Runtime/1d437b4b-cohort-foundations-projection-01'
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\1d437b4b-axone-admission-release-01')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity

def read(path):return json.loads(Path(path).read_bytes())
def live(path):
    for attempt in range(50):
        try:return read(path)
        except json.JSONDecodeError:
            if attempt==49:raise
            time.sleep(.1)
def save(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def sources():
    config=read(OWN/'source.json')
    previous=read(CTL/'cohort-foundations258-native-owner-01/result.json')
    failed_artifact=read(DATA/'Reviews/cohort-foundations258-artifact-admission-01/verification.json')
    assert previous['finished']is True and previous['complete']is False and previous['models_executed']is False
    assert previous['phase']=='admitting_completed_compiled_artifacts_without_rebuild'
    assert 'quantity_reservation'not in previous and 'native_owned_job'not in previous
    assert failed_artifact['finished']is True and failed_artifact['complete']is False and failed_artifact['models_executed']is False
    assert 'cohort_foundations_auxiliary_inventory'in failed_artifact['error']
    for package,repository in((config['pack'],r'C:\Projects\nmsdk-axone-timelearner'),(config['bin_pack'],r'C:\Projects\nmsdk-axone-timelearner\Bin')):
        pack=CTL/package['name'];assert record(pack)=={k:package[k]for k in('bytes','sha256')}
        with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',repository,'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    assert record(Path(__file__))==config['entry_record']
    assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(r'C:\Projects\nmsdk-axone-timelearner','show',config['root_commit']+':'+config['workspace_path'])
    q=read(QUAL/'result.json');assert q['finished']and q['complete']and q['checks']['tests_run']==16 and natural(q['checks_owned_job'])
    assert record(PROTOCOL)=={k:config['protocol'][k]for k in('bytes','sha256')}=={k:q['generated_protocol'][k]for k in('bytes','sha256')}
    published=git(r'C:\Projects\nmsdk-axone-timelearner\Bin','show',config['protocol']['bin_commit']+':'+config['protocol']['workspace_path'])
    assert published==PROTOCOL.read_bytes().replace(b'\r\n',b'\n')
    contract=load('cohort258_actual_contract',GATE.with_name('cohort_foundations_contract.py'));recipe=read(PROTOCOL)
    assert q['root_commit']==recipe['metadata_tools']['root_commit']
    proof=contract.admit_source(recipe,SDK,GATE)
    return config,contract,recipe,proof

def artifact_worker():
    state=dict(kind='axone_cohort153_compiled_artifact_admission',finished=False,complete=False,models_executed=False)
    save(Path.cwd()/'verification.json',state)
    try:
        _,c,recipe,_=sources()
        original=DATA/'Runtime'/c.BUILD_NAME;files=c.inventory(original)
        projected={n:r for n,r in files.items()if not(n.startswith('Lib.CMake/')and n.lower().endswith('.lib'))}
        assert shutil.disk_usage(DATA).free>=64*1024**3+recipe['maximum_expected_primary_bytes']+sum(r['bytes']for r in projected.values())
        assert RUNTIME.is_dir()and c.inventory(RUNTIME)==projected,'retained_runtime_projection_changed'
        state['retained_projection_reused_without_rebuild']=True
        proof=c.admit_runtime(recipe,SDK,GATE,data=DATA,runtime=RUNTIME,cache=BUILD/'CMakeCache.txt',
            wall_seconds=recipe['maximum_wall_seconds'],memory_bytes=recipe['maximum_memory_bytes'],partition='all',case_id=None)
        state.update(complete=True,admission=proof,runtime_projection=str(RUNTIME),static_link_archives_excluded=[n for n in files if n not in projected])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state)
    return 0 if state['complete']else 1

def main():
    config,c,recipe,proof=sources()
    assert not NATIVE.exists()and not(DATA/'Seals'/ATTEMPT).exists()and not(DATA/'Reviews'/ATTEMPT).exists(),'native_already_started_no_retry'
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_full153_cohort_native_owner',finished=False,complete=False,models_executed=False,
        root_commit=ROOT,controller_root_commit=config['root_commit'],metadata_tools_root=recipe['metadata_tools']['root_commit'],
        previous_prestart_owner=record(CTL/'cohort-foundations258-native-owner-01/result.json'),
        previous_prestart_failure=record(DATA/'Reviews/cohort-foundations258-artifact-admission-01/verification.json'),
        training_or_old_native_repeated=False,full_P8_accepted=False,phase='waiting_for_actual_full_build',source_admission=proof)
    def update():save(OUT/'result.json',state)
    update();lock=None;handle=None;api=_Windows()
    try:
        # Retain this exact main handle while waiting; an old status file alone
        # does not prove the build is alive. Never restart a missing process.
        deadline=time.monotonic()+2*86400;missing_since=None
        owned_path=DATA/'Reviews/build-axone-admission-1d437b4b-01/owned-process.json'
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);open_process=kernel.OpenProcess
        open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
        while True:
            owner=live(CTL/'combined-sdk255-build-owner-01/result.json')
            if owner['finished']:break
            if handle is None:
                owned=read(owned_path);handle=open_process(0x101000,False,owned['pid'])
                if handle:
                    assert api.identity(handle)['creation_filetime']==owned['creation_filetime']
                    state['observed_build_main']=dict(owned,query_handle_retained=True);update()
            if handle and api.running(handle):missing_since=None
            else:
                missing_since=missing_since or time.monotonic()
                assert time.monotonic()-missing_since<300,'build_main_closed_parent_not_finalized'
            assert time.monotonic()<deadline,'build_wait_deadline';time.sleep(5)
        observer_deadline=time.monotonic()+300
        while not live(CTL/'p7-build255-auxiliary-observer-01/result.json')['finished']:
            assert time.monotonic()<observer_deadline,'build_observer_not_finalized';time.sleep(1)
        state['phase']='admitting_completed_compiled_artifacts_without_rebuild';update()
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--artifact-worker'],
            output=DATA/'Reviews/cohort-foundations260-artifact-admission-01',memory_bytes=3*1024**3,
            maximum_processes=16,maximum_wall_seconds=1800)as worker:artifact_job=worker.wait()
        state['artifact_owned_job']=artifact_job;update();assert natural(artifact_job)
        artifact=read(DATA/'Reviews/cohort-foundations260-artifact-admission-01/verification.json');assert artifact['complete']
        state.update(artifact_admission=record(DATA/'Reviews/cohort-foundations260-artifact-admission-01/verification.json'),phase='waiting_for_exclusive_native_host_slot');update()
        while lock is None:
            candidate=exclusive_dispatch(CTL/'local-evaluation-admission-worker.lock')
            try:candidate.__enter__();lock=candidate
            except OSError:
                assert time.monotonic()<deadline,'native_host_slot_wait_deadline';time.sleep(1)
        assert not(DATA/'Locks/native-worker.lock.group-active.json').exists(),'unresolved_previous_scientific_group'
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
                ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
        memory=Memory();memory.length=ctypes.sizeof(memory)
        assert kernel.GlobalMemoryStatusEx(ctypes.byref(memory))and memory.available_physical>=12*1024**3,'native_memory_capacity'
        assert shutil.disk_usage(DATA).free>=64*1024**3+recipe['maximum_expected_primary_bytes'],'native_disk_capacity'
        assert not NATIVE.exists()and not(DATA/'Seals'/ATTEMPT).exists(),'native_already_started_no_retry'
        policy=config['capacity_policy'];registry=Path(policy['registry_directory'])
        assert registry.resolve().is_relative_to(CTL)and record(registry/'capability.json')==policy['capability_record']
        pool=DiskCapacity(registry);capability=pool.capability
        assert Path(capability['disk_root']).resolve()==DATA and capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and capability['volume_serial']=='CC129017'
        with pool.transaction()as db:quantity=pool.quantities(db)
        assert quantity['capacity_bytes']-quantity['reserved_bytes']-quantity['committed_bytes']>=recipe['maximum_expected_primary_bytes'],'native_quantity_capacity'
        ticket=pool.reserve(ATTEMPT,'cohort153_full',ROOT,recipe['maximum_expected_primary_bytes'],uuid.uuid4().hex)
        admission=pool.admit(ticket,case_id='cohort153_full',root_commit=ROOT,storage_id=capability['storage_id'],minimum_bytes=recipe['maximum_expected_primary_bytes'])
        state.update(quantity_capacity_before=quantity,quantity_reservation=admission);update()
        state.update(phase='first_real_unsplit153_native',models_executed=None);update()
        args=['--source-root',str(SDK),'--runtime',str(RUNTIME),'--cache',str(BUILD/'CMakeCache.txt'),'--protocol',str(PROTOCOL),
            '--data-root',str(DATA),'--output',str(NATIVE),'--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154',
            '--expected-root-commit',ROOT,'--partition','all','--wall-seconds',str(recipe['maximum_wall_seconds']),
            '--memory-bytes',str(recipe['maximum_memory_bytes'])]
        stop=None
        with OwnedWorker(python=sys.executable,entry=GATE,arguments=args,output=DATA/'Reviews'/ATTEMPT,
            memory_bytes=10*1024**3,maximum_processes=32,maximum_wall_seconds=11400)as worker:
            while True:
                count=total=logs=0
                for path in NATIVE.rglob('*')if NATIVE.exists()else[]:
                    try:
                        if not path.is_file():continue
                        size=path.stat().st_size
                    except FileNotFoundError:continue
                    count+=1;total+=size
                    if path.suffix=='.log':logs+=size
                if total>=recipe['maximum_expected_primary_bytes']-16*1024**2:stop='primary_budget'
                elif logs>=16*1024**2:stop='log_budget'
                elif count>=1000000:stop='primary_file_budget'
                elif shutil.disk_usage(DATA).free<64*1024**3:stop='free_disk_budget'
                job=worker.cancel()if stop else worker.poll()
                if job is not None:break
                time.sleep(1)
        state.update(native_owned_job=job,stop_reason=stop);update();assert job['all_processes_closed']
        seal=load('cohort258_native_archive',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=NATIVE,role='native',
                seal_id=ATTEMPT,maximum_bytes=recipe['maximum_expected_primary_bytes'],maximum_files=1000000))
            seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                verify_pointer=DATA/'Seals'/ATTEMPT/'pointer.archive.json',maximum_bytes=recipe['maximum_expected_primary_bytes'],maximum_files=1000000))
        actual=read(NATIVE/'result.json');state.update(native_pointer=record(DATA/'Seals'/ATTEMPT/'pointer.archive.json'),
            models_executed=True if actual.get('native_checks_passed')is True else None);update()
        pointer=read(DATA/'Seals'/ATTEMPT/'pointer.archive.json')
        state['quantity_settlement']=pool.commit_closed(read(ticket)['token'],pointer['total_bytes'],pointer);update()
        assert natural(job)and stop is None and actual['complete']and actual['native_checks_passed']and actual['expected_cases']==153 and actual['selected_test_id']is None
        state.update(complete=True,phase='full153_closed_independent_reader_and_remaining_P8_still_required')
    except Exception:state['error']=traceback.format_exc()
    finally:
        if handle:api.close(handle)
        if lock is not None:lock.__exit__(None,None,None)
        state['finished']=True;update()
    return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in([],['--artifact-worker'])
    raise SystemExit(artifact_worker()if sys.argv[1:]else main())
