from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,ctypes.wintypes as W,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-native-win-a2';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
name='windows-measured-count-native-closed-build-audit-a1';o=b/'jobs'/name
out=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=name)
for n in ('audit.json','terminal.json','exception.json','kernel-before.json','kernel-after.json'):
 p=o/n
 if p.exists():out[n]=json.loads(p.read_bytes())
script="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-"+name+"');@{state=$t.State;last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)|ForEach-Object {@{guid=$_.InstanceGuid;pid=$_.EnginePID;state=$_.State}})}|ConvertTo-Json -Depth 5 -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
task=json.loads(p.stdout.decode('utf-8-sig'));out['scheduled_task']=task
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
out['actual_task_engines']=[]
for instance in task['instances']:
 h=k.OpenProcess(0x101000,False,instance['pid'])
 if h:
  try:out['actual_task_engines'].append(dict(instance=instance['guid'],pid=instance['pid'],running=api.running(h),identity=api.identity(h)))
  finally:api.close(h)
 else:out['actual_task_engines'].append(dict(instance=instance['guid'],pid=instance['pid'],running=False,error=C.get_last_error()))
print(json.dumps(out))
