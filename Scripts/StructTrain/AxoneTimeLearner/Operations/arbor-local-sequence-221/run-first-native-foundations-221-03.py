"""First Native after independent compiled-artifact admission and exclusive host slot."""
import ctypes,hashlib,importlib.util,json,os,shutil,socket,sys,time,traceback
from contextlib import redirect_stdout
import io
from pathlib import Path
from types import SimpleNamespace
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='1bbf1e8f7d68eeeb8c706ec76a2c1e3f14083cf3';sdk=Path(r'C:\Projects\nmsdk-axone-sdks\1bbf1e8f')
build=Path(r'C:\Projects\nmsdk-axone-builds\1bbf1e8f-arbor-local-sequence-release-01')
out=ctl/'arbor-local-sequence-native-221-owner-03'
attempt='arbor-local-sequence-foundations-1bbf1e8f-01';native=data/'NativeChecks'/attempt
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
sys.path[:0]=[str(sdk),str(sdk/'Scripts/StructTrain/AxoneTimeLearner')];sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.AxoneTimeLearner import generate_arbor_local_sequence_contract as declarations
def read(p):return json.loads(p.read_bytes())
def record(p):
    p=Path(p);raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(p):
    spec=importlib.util.spec_from_file_location('arbor_native_archive',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
state=dict(kind='axone_arbor_local_sequence_first_native_owner',root_commit=root,finished=False,
    complete=False,models_executed=False,native_repeated=False,training_repeated=False,
    scientific_matrix_complete=False,phase='waiting_for_full_build')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save();lock=None
try:
    prior_path=ctl/'arbor-local-sequence-native-221-owner-02/result.json';prior=read(prior_path)
    assert prior['finished']and not prior['complete']and prior['models_executed']is False and 'native_owned_job'not in prior
    assert "'str' object has no attribute 'read_bytes'"in prior['error']
    state['original_prestart_owner_preserved']=record(prior_path)
    deadline=time.monotonic()+2*86400
    proof_path=ctl/'arbor-build-artifact-221-01/result.json';proof=read(proof_path)
    assert proof['complete']and proof['root_commit']==root and proof['full_sdk_compiled']and not proof['models_executed']
    assert proof['original_failed_owner_preserved']and proof['original_failed_native_waiter_preserved']
    for row in proof['evidence']:assert record(row['path'])==row
    owner_path=ctl/'arbor-local-sequence-build-221-owner-03/result.json';owner=read(owner_path)
    assert owner['build_owned_job']==proof['original_build_owned_job']and owner['finished']and not owner['complete']
    state['compiled_artifact_admission']=record(proof_path)
    controller=read(owner_path.parent/'build-controller/result.json')
    assert controller['complete']and controller['full_sdk_compiled']and not controller['models_executed']
    evidence=data/'Builds/build-arbor-local-sequence-1bbf1e8f-01/build-result.json';built=read(evidence)
    assert built['completed']and built['error']is None and all(built[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
    assert len(built['preflight_exits'])==6 and all(r['exit_code']==0 for r in built['preflight_exits'])
    before=source_closure(sdk);assert before==controller['source_before']==controller['source_after']
    assert before['root']['head']==root and all(v['status']==''for v in before.values())
    protocol=sdk/declarations.FOUNDATIONS;recipe=read(protocol);declarations.validate(recipe,sdk)
    assert len(recipe['expected_test_ids'])==115 and recipe['maximum_memory_bytes']==8*1024**3
    state.update(build_evidence=record(evidence),build_owner=record(owner_path),phase='waiting_for_exclusive_native_host_slot');save()
    while lock is None:
        candidate=exclusive_dispatch(ctl/'local-evaluation-admission-worker.lock')
        try:candidate.__enter__();lock=candidate
        except OSError:
            assert time.monotonic()<deadline,'host_slot_wait_deadline';time.sleep(10)
    assert not(data/'Locks/native-worker.lock.group-active.json').exists(),'unresolved_previous_group'
    # The same authority lock serializes scientific group acquisition; active
    # groups are never stopped or displaced. NativeGate owns its separate lock.
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    m=Memory();m.length=ctypes.sizeof(m);assert kernel.GlobalMemoryStatusEx(ctypes.byref(m))
    assert m.available_physical>=12*1024**3 and shutil.disk_usage(data).free>=64*1024**3,'native_host_capacity'
    runtime=data/'Runtime/1bbf1e8f-arbor-foundations-projection-01'
    base=data/'Runtime/1bbf1e8f-arbor-local-sequence-release-01'
    assert not runtime.exists()and not native.exists()and not(data/'Seals'/attempt).exists(),'native_already_started_no_retry'
    original=inventory(base);runtime.mkdir()
    projected={}
    for name,row in original.items():
        if name.startswith('Lib.CMake/')and name.endswith('.lib'):continue
        src=base/name;dst=runtime/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);projected[name]=row
    assert inventory(runtime)==projected and inventory(base)==original
    state.update(phase='first_native_115',models_executed=None,runtime_projection=dict(included_files=len(projected),
        excluded_static_link_archives=[n for n in original if n not in projected],runtime=str(runtime)));save()
    args=['--source-root',str(sdk),'--runtime',str(runtime),'--cache',str(build/'CMakeCache.txt'),
        '--protocol',str(protocol),'--data-root',str(data),'--output',str(native),
        '--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154','--expected-root-commit',root,
        '--partition','all','--wall-seconds','10800','--memory-bytes',str(8*1024**3)]
    stop=None
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        arguments=args,output=data/'Reviews'/attempt,memory_bytes=10*1024**3,maximum_processes=16,
        maximum_wall_seconds=11400)as worker:
        while True:
            files=[p for p in native.rglob('*')if p.is_file()]if native.exists()else[]
            total=sum(p.stat().st_size for p in files);logs=sum(p.stat().st_size for p in files if p.suffix=='.log')
            if total>=2*1024**3-16*1024**2:stop='primary_budget'
            elif logs>=16*1024**2:stop='log_budget'
            elif shutil.disk_usage(data).free<64*1024**3:stop='free_disk_budget'
            result=worker.cancel()if stop else worker.poll()
            if result is not None:break
            time.sleep(.25)
    state.update(native_owned_job=result,stop_reason=stop);save()
    assert result['all_processes_closed'],'native_job_closure_unknown'
    assert(native/'result.json').is_file(),'native_terminal_result_absent'
    seal=load(sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            attempt=native,role='native',seal_id=attempt,maximum_bytes=2*1024**3,maximum_files=1000000))
        seal.verify(SimpleNamespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=data/'Seals'/attempt/'pointer.archive.json',maximum_bytes=2*1024**3,maximum_files=1000000))
    actual=read(native/'result.json');state.update(models_executed=True if actual.get('native_checks_passed')is True else None,
        native_pointer=record(data/'Seals'/attempt/'pointer.archive.json'));save()
    assert result['execution']=='completed'and result['validity']=='valid'and result['returncode']==0 and not result['descendants_terminated']
    assert stop is None and actual['complete']and actual['native_checks_passed']and actual['expected_cases']==115 and actual['selected_test_id']is None
    assert source_closure(sdk)==before and inventory(base)==original and inventory(runtime)==projected
    state.update(complete=True,phase='native_115_complete_independent_scientific_evaluation_pending')
except Exception:state['error']=traceback.format_exc()
finally:
    if lock is not None:lock.__exit__(None,None,None)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
