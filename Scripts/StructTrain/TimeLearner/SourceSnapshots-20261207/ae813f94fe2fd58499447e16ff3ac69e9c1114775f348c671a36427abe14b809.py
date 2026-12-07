from pathlib import Path
import json,subprocess
from datetime import datetime,timezone
script="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-frozen-iti-design-validation-a3');$a=@();foreach($i in $t.GetInstances(0)){$a+=@{instance=$i.InstanceGuid;engine_pid=$i.EnginePID;state=$i.State}};@{state=$t.State;last_result=$t.LastTaskResult;instances=$a}|ConvertTo-Json -Depth 4 -Compress"
result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,check=True)
task=json.loads(result.stdout.decode('utf-8-sig'))
assert task['state']==3 and task['last_result']==0 and not task['instances']
controls=Path('C:/Projects/TimeLearnerWorker/controls/windows-frozen-iti-design-validation-a3')
terminal=json.loads((controls/'terminal.json').read_bytes())
assert terminal['passed'] and terminal['process']['all_processes_closed']
print(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),task=task,
    validation_child_and_task_closed=True,source_root=terminal['source_root'],native_model_executed=False)))
