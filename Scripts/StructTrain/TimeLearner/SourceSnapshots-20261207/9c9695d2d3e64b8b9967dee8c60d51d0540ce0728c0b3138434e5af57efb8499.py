from pathlib import Path
import json,subprocess
b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-offline-n4-branch-on-a2';v=dict(output_exists=r.exists(),records={})
for n in ('Console-smokes-accepted.json','science-started.json','terminal.json','exception.json','science-train/process/owned-process.json','science-train/process-result.json'):
 p=r/n
 if p.is_file() and p.stat().st_size<256*1024:v['records'][n]=json.loads(p.read_bytes())
v['smoke_results']=[str(p.relative_to(r)) for p in r.glob('*/train/audit.json')]
code="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-windows-offline-n4-branch-on-a2');@{last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)|ForEach-Object{@{instance=$_.InstanceGuid;engine_pid=$_.EnginePID;state=$_.State}})}|ConvertTo-Json -Depth 5 -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
v['task']=json.loads(p.stdout.decode('utf-8-sig')) if p.returncode==0 else dict(observation_error=True)
print(json.dumps(v))
