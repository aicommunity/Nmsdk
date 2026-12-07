from pathlib import Path
import ctypes as C,json,subprocess
from ctypes import wintypes as W
b=Path('C:/Projects/TimeLearnerWorker')
names=('windows-terminal-physical-data8-closed-build-audit-a1','windows-terminal-physical-data8-native78-a1','windows-terminal-physical-data8-python3-a1')
rows=[]
for name in names:
    p=b/'jobs'/name;row=dict(job=name,output_exists=p.is_dir(),records={})
    for relative in ('terminal.json','exception.json','audit.json','gate-result.json','native-gate/result.json','native-gate/process/result.json','process-result.json','validation/result.json'):
        f=p/relative
        if f.is_file() and f.stat().st_size<200000:row['records'][relative]=json.loads(f.read_bytes())
    owned=p/'native-gate/process/owned-process.json'
    if not owned.is_file():owned=p/'process/owned-process.json'
    if owned.is_file():
        owner=json.loads(owned.read_bytes());row['owned_process']=owner
        k=C.WinDLL('kernel32',use_last_error=True)
        op=k.OpenJobObjectW;op.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];op.restype=W.HANDLE
        close=k.CloseHandle;close.argtypes=[W.HANDLE];close.restype=W.BOOL
        class Basic(C.Structure):
            _fields_=[('user',C.c_int64),('kernel',C.c_int64),('period_user',C.c_int64),('period_kernel',C.c_int64),('faults',W.DWORD),('total',W.DWORD),('active',W.DWORD),('terminated',W.DWORD)]
        h=op(4,False,owner['job_name'])
        if h:
            try:
                info=Basic();q=k.QueryInformationJobObject;q.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p];q.restype=W.BOOL
                if not q(h,1,C.byref(info),C.sizeof(info),None):raise C.WinError(C.get_last_error())
                row['kernel_job']=dict(name=owner['job_name'],active_processes=info.active,total_processes=info.total)
            finally:close(h)
        else:row['kernel_job']=dict(name=owner['job_name'],open_error=C.get_last_error())
    for relative in ('native-gate/process/stdout.log','native-gate/process/stderr.log','process/stdout.log','process/stderr.log'):
        f=p/relative
        if f.is_file():
            with f.open('rb') as stream:stream.seek(max(0,f.stat().st_size-1600));tail=stream.read().decode('utf-8',errors='replace')
            row.setdefault('logs',[]).append(dict(name=relative,bytes=f.stat().st_size,tail=tail))
    rows.append(row)
quoted=','.join("'TimeLearner-"+n+"'" for n in names)
command="$ErrorActionPreference='Stop';$tlScheduler=New-Object -ComObject Schedule.Service;$tlScheduler.Connect();$tlRows=@();foreach($tlName in @("+quoted+")){try{$tlTask=$tlScheduler.GetFolder('\\').GetTask($tlName);$tlInstances=@($tlTask.GetInstances(0)|ForEach-Object {@{instance=$_.InstanceGuid;engine_pid=$_.EnginePID;state=$_.State}});$tlRows+=@{task=$tlName;registered=$true;instances=$tlInstances}}catch{$tlRows+=@{task=$tlName;registered=$false;query_error=$true}}};ConvertTo-Json -InputObject $tlRows -Depth 5 -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
assert p.returncode==0
print(json.dumps(dict(jobs=rows,tasks=json.loads(p.stdout.decode('utf-8-sig')),scientific_verdict=None)))
