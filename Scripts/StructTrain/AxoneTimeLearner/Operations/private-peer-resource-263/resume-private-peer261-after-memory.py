"""Wait for the declared memory floor, then build the already prepared SDK once."""
import ctypes,hashlib,json,os,shutil,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c')
ROOT='ce7def2ee29790f77d791f5d43e3da7780ab3fb6';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OUT=CTL/'private-peer-sdk261-build-owner-02';OLD=CTL/'private-peer-sdk261-build-owner-01'
REVIEW=DATA/'Reviews/build-axone-admission-ce7def2e-01'
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\ce7def2e-axone-admission-release-01')
RUNTIME=DATA/'Runtime/ce7def2e-axone-admission-release-01';EVIDENCE=DATA/'Builds/build-axone-admission-ce7def2e-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
def first_build_only():
    assert all(not p.exists()for p in(BUILD,RUNTIME,REVIEW,EVIDENCE,OLD/'build-controller',OUT/'build-controller')),'a_build_already_started_no_retry'
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
        ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
def available_memory():
    m=Memory();m.length=ctypes.sizeof(m);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes=[ctypes.POINTER(Memory)];kernel.GlobalMemoryStatusEx.restype=ctypes.c_int
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(m)):raise ctypes.WinError(ctypes.get_last_error())
    return dict(total_physical=int(m.total_physical),available_physical=int(m.available_physical),load_percent=int(m.load))

def main():
    config=read(CTL/'private-peer-sdk261-resource-source-01/source.json');own=Path(__file__)
    assert record(own)==config['entry_record']and config['compiled_root_commit']==ROOT
    pack=CTL/config['pack']['name'];assert record(pack)=={k:config['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    assert own.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['producer_source_commit']+':'+config['workspace_path'])
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_private_peer_full_SDK_build_owner',finished=False,complete=False,models_executed=False,
        root_commit=ROOT,compiler_jobs=1,preparation_repeated=False,compiler_or_models_repeated=False,original_failure_preserved=True,
        required_available_physical_bytes=10*1024**3,phase='checking_prepared_SDK_after_prestart_resource_refusal')
    def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        old=read(OLD/'result.json');assert old['finished']is True and old['complete']is False and old['root_commit']==ROOT
        assert old['models_executed']is False and old['phase']=='fresh_exact_SDK'and 'single_compiler_memory_preflight'in old['error']
        assert 'build_owned_job'not in old and 'full_build_result'not in old and natural(old['prepare_owned_job'])
        assert old['accepted_private_CPP_sources_verified']==607 and old['actual_physical_test_ids_declared']==175 and old['physical_tests_executed']==0
        setup=DATA/'Setup/prepare-axone-admission-ce7def2e-01/initialization.json';prepared=read(setup)
        assert prepared['completed']is True and prepared['root_commit']==ROOT and prepared.get('error')is None
        first_build_only();before=source_closure(SDK);base_before=source_closure(BASE)
        main_source=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');main_before=source_closure(main_source)
        assert before['root']['head']==ROOT and all(v['status']==''and ('recorded_gitlink'not in v or v['head']==v['recorded_gitlink'])for v in before.values())
        rows=read(CTL/'private-peers259-source-qualification-02/source-files.json');assert len(rows)==607
        for r in rows:
            accepted=CTL/'private-peers259-source-qualification-02/source'/r['path']
            assert record(accepted)=={k:r[k]for k in('bytes','sha256')}
            assert(SDK/r['path']).read_bytes().replace(b'\r\n',b'\n')==accepted.read_bytes().replace(b'\r\n',b'\n')
        state.update(accepted_private_CPP_sources_verified=607,actual_physical_test_ids_declared=175,physical_tests_executed=0,
            original_prestart_refusal=dict(path=str(OLD/'result.json'),**record(OLD/'result.json')),
            completed_preparation=dict(path=str(setup),**record(setup)),phase='waiting_for_10GiB_available_physical_memory')
        deadline=time.monotonic()+2*86400;state['resource_wait_deadline_unix']=time.time()+2*86400;save()
        while True:
            memory=available_memory();state.update(last_memory_probe=memory,last_probe_unix=time.time());save()
            if memory['available_physical']>=state['required_available_physical_bytes']:
                assert shutil.disk_usage('C:/').free>=40*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3
                first_build_only();assert source_closure(SDK)==before
                assert record(setup)=={k:state['completed_preparation'][k]for k in('bytes','sha256')}
                memory=available_memory()
                if memory['available_physical']>=state['required_available_physical_bytes']:break
            assert time.monotonic()<deadline,'resource_wait_deadline';time.sleep(5)
        state.update(available_memory_before_build=memory['available_physical'],phase='first_full_single_compiler_build');save()
        with OwnedWorker(python=sys.executable,entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15AxoneAdmissionBuild255.py',
            arguments=['--root-commit',ROOT,'--output',str(OUT/'build-controller')],output=REVIEW,
            memory_bytes=6*1024**3,maximum_processes=64,maximum_wall_seconds=21600)as worker:job=worker.wait()
        state['build_owned_job']=job;save();built=read(OUT/'build-controller/result.json');state['full_build_result']=built;save()
        assert natural(job)and built['complete']and built['full_sdk_compiled']and built['actual_P7_translation_unit_compiled']and built['actual_P8_translation_unit_compiled']
        assert source_closure(SDK)==before and source_closure(BASE)==base_before and source_closure(main_source)==main_before
        state.update(complete=True,phase='runtime_and_full175_native_still_required',reference_and_active_main_sources_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
