"""Query owned compiler auxiliaries; do not terminate or reconfigure anything."""
import ctypes as C,hashlib,json,os,socket,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
import ast,subprocess
config=json.loads((CTL/'interleaved-sdk269-source-03/source.json').read_bytes())
row=next(r for r in config['files']if r['name']==Path(__file__).name)
assert len(Path(__file__).read_bytes())==row['bytes']and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==row['sha256']
if not sys.argv[1:]:
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    own=CTL/'interleaved-sdk269-auxiliary-owner-03';assert not own.exists();own.mkdir()
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=DATA/'Reviews/interleaved-sdk269-auxiliary-observer-03',memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=2*86400+7*3600+600)as worker:job=worker.wait()
    proof=json.loads((CTL/'interleaved-sdk269-auxiliary-observer-03/result.json').read_bytes())
    complete=job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']and proof['complete']and proof['finished']
    (own/'result.json').write_text(json.dumps(dict(complete=complete,finished=True,models_executed=False,owned_job=job,observer=proof),indent=2)+'\n')
    raise SystemExit(0 if complete else 1)
assert sys.argv[1:]==['--worker']
out=CTL/'interleaved-sdk269-auxiliary-observer-03';assert not out.exists();out.mkdir()
review=DATA/('Reviews/build-axone-admission-'+config['root'][:8]+'-01');owner=CTL/'interleaved-sdk269-build-owner-03/result.json'
state=dict(kind='axone_interleaved195_query_only_build_auxiliaries',finished=False,complete=False,models_executed=False,
    processes_stopped=False,job_limits_changed=False,producer_source_commit=config['producer_root'],compiled_root_commit=config['root'],auxiliaries=[])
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
        try:prior=read(owner)
        except FileNotFoundError:prior={'finished':False}
        assert not prior['finished'],'build_never_started'
        assert time.monotonic()<deadline,'build_start_wait_deadline';time.sleep(1)
    owned=read(review/'owned-process.json');request=read(review/'request.json')
    assert request['job_name']==owned['job_name']
    assert Path(request['entry']['path'])==Path(r'C:\Projects\nmsdk-axone-sdks')/config['root'][:8]/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15InterleavedAdmissionBuild269.py'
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
