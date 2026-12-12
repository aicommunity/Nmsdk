import sys,json,subprocess,time,ctypes as C,os
from pathlib import Path
helper,owned,tool,*arguments=sys.argv[1:];sys.path.insert(0,helper)
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();info=json.loads(Path(owned).read_bytes())
open_job=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
open_process.restype=api.W.HANDLE;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD]
job=open_job(4,False,info['job_name']);assert job
try:
    result=subprocess.run([tool,*arguments]).returncode
    # Wait for this toolchain's own telemetry child to end naturally. Never
    # terminate, detach, or exempt any process from the backend closure gate.
    deadline=time.monotonic()+120
    waited=set()
    while True:
        live=[]
        for pid in api.pids(job):
            if pid==os.getpid():continue
            handle=open_process(0x1000,False,pid)
            if not handle:continue
            try:
                inside=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(inside)))
                if not inside.value:continue
                identity=api.identity(handle)
                if Path(identity['executable']).name.lower()=='vctip.exe':
                    live.append(pid);key=(pid,identity['creation_filetime'])
                    if key not in waited:print('waiting_for_owned_tool_child',json.dumps(identity),flush=True);waited.add(key)
            finally:api.close(handle)
        if not live:break
        assert time.monotonic()<deadline,'owned_tool_child_did_not_exit'
        time.sleep(.25)
    sys.exit(result)
finally:api.close(job)
