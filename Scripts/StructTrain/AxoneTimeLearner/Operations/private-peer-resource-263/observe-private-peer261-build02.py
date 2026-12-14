"""Query owned compiler auxiliaries; do not terminate or reconfigure anything."""
import ctypes as C,hashlib,json,os,socket,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
import ast,subprocess
config=json.loads((CTL/'private-peer-sdk261-observer-source-02/source.json').read_bytes())
raw=Path(__file__).read_bytes();ast.parse(raw)
assert hashlib.sha256(raw).hexdigest()==config['sha256']
pack=CTL/'263-root-01.pack';assert hashlib.sha256(pack.read_bytes()).hexdigest()==config['pack_sha256']
with pack.open('rb')as f:
    done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
assert done.returncode==0,done.stderr.decode(errors='replace')
published=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',config['producer_source_commit']+':'+config['workspace_path']],creationflags=0x08000000)
assert raw.replace(b'\r\n',b'\n')==published
out=CTL/'private-peer-sdk261-auxiliary-observer-02';assert not out.exists();out.mkdir()
review=DATA/('Reviews/build-axone-admission-'+config['build_root_commit'][:8]+'-01');owner=CTL/'private-peer-sdk261-build-owner-02/result.json'
state=dict(kind='axone_retained_P7_query_only_build_auxiliaries',finished=False,complete=False,models_executed=False,
    processes_stopped=False,job_limits_changed=False,producer_source_commit=config['producer_source_commit'],auxiliaries=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def read(p):
    for attempt in range(50):
        try:return json.loads(Path(p).read_bytes())
        except json.JSONDecodeError:
            if attempt==49:raise
            time.sleep(.01)
def record(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
save();api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
handles={};job=None
try:
    deadline=time.monotonic()+2*86400+7*3600
    while not(review/'owned-process.json').exists():
        prior=read(owner);assert not prior['finished'],'build_never_started'
        assert time.monotonic()<deadline,'build_start_wait_deadline';time.sleep(1)
    owned=read(review/'owned-process.json');request=read(review/'request.json')
    assert request['job_name']==owned['job_name']
    assert Path(request['entry']['path'])==Path(r'C:\Projects\nmsdk-axone-sdks')/config['build_root_commit'][:8]/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15AxoneAdmissionBuild255.py'
    state['observed_job']=owned;save()
    job=open_job(4,False,owned['job_name']);assert job,'same_session_live_owned_job_required'
    main=open_process(0x101000,False,owned['pid']);assert main
    try:
        assert api.identity(main)['creation_filetime']==owned['creation_filetime']
        belongs=api.W.BOOL();api.check(api.in_job(main,job,C.byref(belongs)));assert belongs.value
    finally:api.close(main)
    toolset=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin')
    images=[Path(r'C:\Windows\System32\conhost.exe')]+[p for name in('vctip.exe','mspdbsrv.exe')for p in toolset.rglob(name)]
    while True:
        for pid in api.pids(job):
            process=open_process(0x101000,False,pid)
            if not process:continue
            keep=False
            try:
                identity=api.identity(process);key=(pid,identity['creation_filetime']);image=Path(identity['executable'])
                if key in handles or not any(os.path.samefile(image,expected)for expected in images):continue
                belongs=api.W.BOOL();api.check(api.in_job(process,job,C.byref(belongs)));assert belongs.value
                handles[key]=process;keep=True
                state['auxiliaries'].append(dict(pid=pid,**identity,job_membership_verified=True,query_handle_retained=True,
                    observed_unix=time.time(),image_record=record(image),same_handle_exit_times=None));save()
            except OSError:pass
            finally:
                if not keep:api.close(process)
        try:actual=read(review/'result.json')
        except(FileNotFoundError,json.JSONDecodeError):actual=None
        if actual is not None:
            assert actual['all_processes_closed']is True and not api.pids(job)
            for row in state['auxiliaries']:
                handle=handles[(row['pid'],row['creation_filetime'])];assert not api.running(handle)
                values=exited_process_times(api,handle);assert values['creation_filetime']==row['creation_filetime']
                assert int(values['exit_filetime'])>int(values['creation_filetime'])
                row['same_handle_exit_times']=values;assert record(Path(row['executable']))==row['image_record']
            state.update(complete=True,build_owned_job_result=actual);break
        assert time.monotonic()<deadline,'query_observation_deadline';time.sleep(.5)
except Exception:state['error']=traceback.format_exc()
finally:
    for handle in handles.values():api.close(handle)
    if job:api.close(job)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
