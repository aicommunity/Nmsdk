"""Read-only process identities from the existing P8 build Job; never stop it."""
import ctypes as C,json,socket,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
ctl=Path(r'C:\Projects\nmsdk-axone-control');out=ctl/'arbor-build-job-watch-218-01'
review=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\build-arbor-local-sequence-feb4102c-01')
owned=json.loads((review/'owned-process.json').read_bytes())
assert owned['job_name']==r'Local\AxoneWorker-7f0d93f1-7082-4ca2-9d42-43aadddb2b88'
assert not out.exists();out.mkdir()
state=dict(kind='axone_passive_owned_build_process_observer',finished=False,complete=False,models_executed=False,
           processes_stopped=False,job_limits_changed=False,observed_job=owned,processes_observed=0,auxiliary_identities=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save();api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
job=None;seen=set()
try:
    job=open_job(4,False,owned['job_name']);assert job,'same_session_build_job_not_available'
    handle=open_process(0x101000,False,owned['pid']);assert handle
    try:
        assert api.identity(handle)=={k:owned[k]for k in('executable','creation_filetime')}
        belongs=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(belongs)));assert belongs.value
    finally:api.close(handle)
    deadline=time.monotonic()+6*3600
    with (out/'identities.jsonl').open('x')as stream:
        while True:
            for pid in api.pids(job):
                process=open_process(0x1000,False,pid)
                if not process:continue
                try:
                    belongs=api.W.BOOL();api.check(api.in_job(process,job,C.byref(belongs)))
                    if not belongs.value:continue
                    identity=api.identity(process);key=(pid,identity['creation_filetime'])
                    if key in seen:continue
                    seen.add(key);row=dict(pid=pid,observed_unix=time.time(),job_membership_verified=True,**identity)
                    stream.write(json.dumps(row)+'\n');stream.flush()
                    if Path(identity['executable']).name.lower()in('vctip.exe','mspdbsrv.exe'):state['auxiliary_identities'].append(row)
                    state['processes_observed']=len(seen);save()
                except OSError:pass # An observed build child may exit while its handle is queried.
                finally:api.close(process)
            result=review/'result.json'
            if result.exists():
                actual=json.loads(result.read_bytes());assert actual['all_processes_closed'] and not api.pids(job)
                state.update(complete=True,build_owned_job_result=actual);break
            assert time.monotonic()<deadline,'passive_observation_deadline'
            time.sleep(2)
except Exception:state['error']=traceback.format_exc()
finally:
    if job:api.close(job)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
