from pathlib import Path
import json,ctypes as C,subprocess
from ctypes import wintypes as W
p=Path('C:/Projects/TimeLearnerWorker/jobs/windows-terminal-physical-data8-native108-a5')
r={'output_exists':p.is_dir(),'records':{}}
for name in ('terminal.json','exception.json','gate-result.json','native-gate/process/result.json','native-gate/process/owned-process.json'):
 f=p/name
 if f.is_file():r['records'][name]=json.loads(f.read_bytes())
owned=r['records'].get('native-gate/process/owned-process.json')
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
   r['kernel_job']={'name':owned['job_name'],'active_processes':info.active,'total_processes':info.total}
  finally:close(h)
 else:r['kernel_job']={'name':owned['job_name'],'open_error':C.get_last_error()}
r['logs']=[]
for name in ('native-gate/process/stdout.log','native-gate/process/stderr.log'):
 f=p/name
 if f.is_file():
  with f.open('rb') as s:s.seek(max(0,f.stat().st_size-1800));tail=s.read().decode('utf-8',errors='replace')
  r['logs'].append({'name':name,'bytes':f.stat().st_size,'tail':tail})
r['preparation_files']=[dict(name=x.name,bytes=x.stat().st_size) for x in p.iterdir() if x.is_file()] if p.is_dir() else []
code="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-windows-terminal-physical-data8-native108-a5');$i=@();foreach($v in $t.GetInstances(0)){$i+=@{instance=$v.InstanceGuid;engine_pid=$v.EnginePID;state=$v.State}};@{name=$t.Name;last_result=$t.LastTaskResult;instances=$i}|ConvertTo-Json -Depth 4 -Compress"
task=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
assert task.returncode==0
r['task']=json.loads(task.stdout.decode('utf-8-sig'))
print(json.dumps(r))
