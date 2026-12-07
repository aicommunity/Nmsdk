from pathlib import Path
import sys,json,ctypes as C
from ctypes import wintypes as W
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-retained-alias-recovery-a1'))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
j=b/'jobs/windows-elder-single-sweep-baseline8-a1';r={};owned=j/'native-process/owned-process.json'
for n in ('controls.json','native-process/result.json','native-process-result.json','terminal.json','exception.json','metrics.json','observations-readback.json','prepare-process-result.json','audit-process-result.json'):
 p=j/n
 if p.is_file():r[n]=json.loads(p.read_bytes())
for n in ('native-process/stdout.log','native-process/stderr.log'):
 p=j/n
 if p.is_file():
  with p.open('rb') as f:f.seek(max(0,p.stat().st_size-1800));raw=f.read(1800)
  r[n]=dict(bytes=p.stat().st_size,tail=raw.decode('utf-8',errors='replace'))
if owned.is_file():
 o=json.loads(owned.read_bytes());api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True);oj=kernel.OpenJobObjectW;oj.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];oj.restype=W.HANDLE;h=oj(4,False,o['job_name']);r['job_binding']=dict(pid=o['pid'],creation_filetime=o['creation_filetime'],job_name=o['job_name'])
 if h:
  try:r['kernel_job']=dict(limits=api.limits(h),pids=api.pids(h))
  finally:api.close(h)
 else:r['kernel_job']=dict(absent=True,error=C.get_last_error())
 op=kernel.OpenProcess;op.argtypes=[W.DWORD,W.BOOL,W.DWORD];op.restype=W.HANDLE;process=op(0x100000|0x1000,False,o['pid'])
 if process:
  try:r['kernel_process']=dict(identity=api.identity(process),running=api.running(process))
  finally:api.close(process)
 else:r['kernel_process']=dict(absent=True,error=C.get_last_error())
print(json.dumps(r))
