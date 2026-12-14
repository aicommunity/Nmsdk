"""Keep query handles to actual VCTIP children until the existing build closes.

No process is created, terminated or given changed limits by this observer.
"""
import ctypes as C,hashlib,json,socket,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
review=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\build-arbor-local-sequence-feb4102c-01')
owned=json.loads((review/'owned-process.json').read_bytes())
assert owned['job_name']==r'Local\AxoneWorker-7f0d93f1-7082-4ca2-9d42-43aadddb2b88'
out=Path(r'C:\Projects\nmsdk-axone-control\arbor-vctip-lifetimes-218-01');assert not out.exists();out.mkdir()
image=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe').resolve(strict=True)
def file_record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
state=dict(kind='axone_query_only_build_auxiliary_lifetimes',finished=False,complete=False,processes_stopped=False,
           models_executed=False,job_limits_changed=False,observed_job=owned,expected_image=file_record(image),auxiliaries=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save();api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
handles={};job=None
try:
    job=open_job(4,False,owned['job_name']);assert job,'same_session_job_required'
    deadline=time.monotonic()+6*3600
    while True:
        for pid in api.pids(job):
            process=open_process(0x101000,False,pid)
            if not process:continue
            keep=False
            try:
                identity=api.identity(process);key=(pid,identity['creation_filetime'])
                if key in handles or Path(identity['executable']).resolve()!=image:continue
                belongs=api.W.BOOL();api.check(api.in_job(process,job,C.byref(belongs)));assert belongs.value
                handles[key]=process;keep=True
                state['auxiliaries'].append(dict(pid=pid,**identity,job_membership_verified=True,query_handle_retained=True,
                    observed_unix=time.time(),same_handle_exit_times=None));save()
            except OSError:pass
            finally:
                if not keep:api.close(process)
        result=review/'result.json'
        try:actual=json.loads(result.read_bytes())
        except(FileNotFoundError,json.JSONDecodeError):actual=None
        if actual is not None:
            assert actual['all_processes_closed'] and not api.pids(job)
            for row in state['auxiliaries']:
                handle=handles[(row['pid'],row['creation_filetime'])];assert not api.running(handle)
                assert api.identity(handle)=={k:row[k]for k in('executable','creation_filetime')}
                times=[api.W.FILETIME()for _ in range(4)];api.check(api.process_times(handle,*[C.byref(t)for t in times]))
                row['same_handle_exit_times']={name:str((int(t.dwHighDateTime)<<32)|int(t.dwLowDateTime))
                    for name,t in zip(('creation_filetime','exit_filetime','kernel_time_100ns','user_time_100ns'),times)}
            assert file_record(image)==state['expected_image']
            state.update(complete=True,build_owned_job_result=actual);break
        assert time.monotonic()<deadline,'query_observation_deadline'
        time.sleep(2)
except Exception:state['error']=traceback.format_exc()
finally:
    for handle in handles.values():api.close(handle)
    if job:api.close(job)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
