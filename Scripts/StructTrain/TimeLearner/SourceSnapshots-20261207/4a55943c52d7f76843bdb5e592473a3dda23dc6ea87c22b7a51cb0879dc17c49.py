from pathlib import Path
import json,subprocess,ctypes as C
from ctypes import wintypes as W
b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-offline-n4-branch-on-a2';v=dict(output_exists=r.exists(),records={})
for n in ('Console-smokes-accepted.json','science-started.json','terminal.json','exception.json','science-train/process/owned-process.json','science-train/process-result.json'):
 p=r/n
 if p.is_file() and p.stat().st_size<256*1024:v['records'][n]=json.loads(p.read_bytes())
owned=v['records'].get('science-train/process/owned-process.json')
if owned:
 k=C.WinDLL('kernel32',use_last_error=True)
 op=k.OpenJobObjectW;op.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];op.restype=W.HANDLE
 close=k.CloseHandle;close.argtypes=[W.HANDLE];close.restype=W.BOOL
 class Basic(C.Structure):
  _fields_=[('user',C.c_int64),('kernel',C.c_int64),('period_user',C.c_int64),('period_kernel',C.c_int64),('faults',W.DWORD),('total',W.DWORD),('active',W.DWORD),('terminated',W.DWORD)]
 h=op(4,False,owned['job_name'])
 if h:
  try:
   info=Basic();q=k.QueryInformationJobObject;q.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p];q.restype=W.BOOL
   if not q(h,1,C.byref(info),C.sizeof(info),None):raise C.WinError(C.get_last_error())
   v['kernel_job']={'name':owned['job_name'],'active_processes':info.active,'total_processes':info.total}
  finally:close(h)
 else:v['kernel_job']={'name':owned['job_name'],'open_error':C.get_last_error()}
v['smoke_results']=[str(p.relative_to(r)) for p in r.glob('*/train/audit.json')]
code="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-windows-offline-n4-branch-on-a2');@{last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)|ForEach-Object{@{instance=$_.InstanceGuid;engine_pid=$_.EnginePID;state=$_.State}})}|ConvertTo-Json -Depth 5 -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
v['task']=json.loads(p.stdout.decode('utf-8-sig')) if p.returncode==0 else dict(observation_error=True)
print(json.dumps(v))
