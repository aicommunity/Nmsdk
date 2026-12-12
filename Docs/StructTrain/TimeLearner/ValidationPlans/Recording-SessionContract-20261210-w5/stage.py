import sys,json,subprocess,time,ctypes as C,os,hashlib
from pathlib import Path
helper,owned,tool,*arguments=sys.argv[1:];sys.path.insert(0,helper)
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();info=json.loads(Path(owned).read_bytes())
open_job=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
open_process.restype=api.W.HANDLE;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD]
job=open_job(4,False,info['job_name']);assert job
request=json.loads((Path(__file__).parent/'request.json').read_bytes())
telemetry=next(r for r in request['dependencies'] if Path(r['path']).name.lower()=='vctip.exe')
kernel=C.WinDLL('kernel32',use_last_error=True)
terminate=kernel.TerminateProcess;terminate.restype=api.W.BOOL;terminate.argtypes=[api.W.HANDLE,api.W.UINT]
wait=kernel.WaitForSingleObject;wait.restype=api.W.DWORD;wait.argtypes=[api.W.HANDLE,api.W.DWORD]
try:
    result=subprocess.run([tool,*arguments],stdin=subprocess.DEVNULL,stdout=sys.stdout,stderr=sys.stderr,creationflags=0x08000000).returncode
    # Close only the pinned toolchain telemetry uploader after the command exits.
    # Compiler/linker/test descendants remain subject to the unchanged strict
    # backend gate; none is detached or exempted.
    # MSBuild may attach this wrapper to a temporary console. Detach this
    # wrapper after the command exits so its console host can close naturally.
    kernel.FreeConsole()
    deadline=time.monotonic()+30
    waited=set()
    while True:
        live=[]
        for pid in api.pids(job):
            if pid==os.getpid():continue
            handle=open_process(0x101001,False,pid)
            if not handle:continue
            try:
                inside=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(inside)))
                if not inside.value:continue
                live.append(pid);identity=api.identity(handle)
                if Path(identity['executable']).name.lower()=='vctip.exe':
                    path=Path(identity['executable']);assert path.resolve()==Path(telemetry['path']).resolve()
                    assert path.stat().st_size==telemetry['size'] and hashlib.sha256(path.read_bytes()).hexdigest()==telemetry['sha256']
                    api.check(terminate(handle,0));assert wait(handle,10000)==0
                    print('closed_owned_tool_telemetry_after_command',json.dumps(identity),flush=True)
                    key=(pid,identity['creation_filetime'])
                    if key not in waited:print('owned_tool_telemetry_identity_verified',json.dumps(identity),flush=True);waited.add(key)
            except OSError:
                # Opaque or exiting OS child: retain it in the wait set.
                # Never kill it or let the wrapper succeed while it remains.
                pass
            finally:api.close(handle)
        if not live:break
        assert time.monotonic()<deadline,'owned_tool_child_did_not_exit'
        time.sleep(.25)
    sys.exit(result)
finally:api.close(job)
