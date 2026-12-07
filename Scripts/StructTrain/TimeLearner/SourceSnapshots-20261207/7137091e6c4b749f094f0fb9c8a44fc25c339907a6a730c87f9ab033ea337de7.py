from pathlib import Path
from datetime import datetime, timezone
import ctypes as C, ctypes.wintypes as W, json, subprocess, sys
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-measured-count-native-win-a3'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
name='windows-measured-count-native-closed-build-audit-a2';output=base/'jobs'/name
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=name)
for filename in ('audit.json','terminal.json','exception.json','kernel-before.json','kernel-after.json'):
    path=output/filename
    if path.exists():result[filename]=json.loads(path.read_bytes())
command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-"+name+"');@{state=$t.State;last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)|ForEach-Object {@{guid=$_.InstanceGuid;pid=$_.EnginePID;state=$_.State}})}|ConvertTo-Json -Depth 5 -Compress"
process=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
task=json.loads(process.stdout.decode('utf-8-sig'));result['scheduled_task']=task
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
result['actual_task_engines']=[]
for instance in task['instances']:
    handle=kernel.OpenProcess(0x101000,False,instance['pid'])
    if handle:
        try:result['actual_task_engines'].append(dict(instance=instance['guid'],pid=instance['pid'],running=api.running(handle),identity=api.identity(handle)))
        finally:api.close(handle)
    else:result['actual_task_engines'].append(dict(instance=instance['guid'],pid=instance['pid'],running=False,error=C.get_last_error()))
result['cohort_ids']=json.loads((base/'controls/measured-count-native-win-a3/cohort.json').read_bytes())['expected_test_ids']
print(json.dumps(result))
