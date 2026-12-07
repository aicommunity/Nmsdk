from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-measured-count-physical-export-replay-queue-q1';v=dict(observed_utc=datetime.now(timezone.utc).isoformat())
for n in ('orchestration.json','dispatch.json','owner.json','state.json','terminal.json','exception.json','source-closure.json','prepare-export-result.json','export-admission.json','prepare-replay-result.json','replay-admission.json'):
 if(c/n).exists():v[n]=json.loads((c/n).read_bytes())
for name in ('windows-measured-count-recognition-physical-export-q1','windows-measured-count-recognition-physical-replay-q1'):
 leaf=b/'controls'/name;out=b/'jobs'/name;row={}
 for n in ('specification.json',):
  if(leaf/n).exists():row[n]=json.loads((leaf/n).read_bytes())
 for n in ('process-result.json','terminal.json','exception.json','native/execution.json'):
  if(out/n).exists():row[n]=json.loads((out/n).read_bytes())
 row['native_file_count']=sum(x.is_file()for x in(out/'native').iterdir())if(out/'native').exists()else 0
 v[name]=row
text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-physical-export-replay-queue-q1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=15);v['task']=json.loads(r.stdout.decode('utf-8-sig'));print(json.dumps(v,allow_nan=False))
