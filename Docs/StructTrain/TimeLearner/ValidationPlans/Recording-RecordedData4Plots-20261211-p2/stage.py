import sys,json,subprocess,time,ctypes as C,os
from pathlib import Path
helper,owned,tool,*arguments=sys.argv[1:];sys.path.insert(0,helper)
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();info=json.loads(Path(owned).read_bytes());kernel=C.WinDLL('kernel32',use_last_error=True)
open_job=kernel.OpenJobObjectW;open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
job=open_job(4,False,info['job_name']);assert job
try:
 result=subprocess.run([tool,*arguments],stdin=subprocess.DEVNULL,stdout=sys.stdout,stderr=sys.stderr,creationflags=0x08000000).returncode
 # Let the owned console host close; no child is detached, exempted or killed.
 kernel.FreeConsole();deadline=time.monotonic()+30
 while any(pid!=os.getpid() for pid in api.pids(job)):
  assert time.monotonic()<deadline,'owned_verification_descendant_did_not_exit'
  time.sleep(.25)
 raise SystemExit(result)
finally:api.close(job)
