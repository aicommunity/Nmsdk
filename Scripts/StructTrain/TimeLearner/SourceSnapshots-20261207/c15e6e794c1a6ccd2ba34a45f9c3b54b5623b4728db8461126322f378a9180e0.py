from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-count-DATA-pipeline-win-a1'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();mem=api.Memory();mem.length=C.sizeof(mem);api.check(api.memory_status(C.byref(mem)))
out=dict(observed_utc=datetime.now(timezone.utc).isoformat(),available_physical_bytes=int(mem.available_physical),jobs={})
for name in ('windows-measured-count-stopped-baseline-k1','windows-measured-count-stopped-threshold-k1'):
 c=b/'controls'/name;row={}
 for n in ('orchestration-terminal.json','independent-audit.json','orchestration.json','preparation-result.json'):
  p=c/n
  if p.exists():row[n]=dict(file=file_record(p),data=json.loads(p.read_bytes()))
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-"+name+"');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=15)
 row['task']=json.loads(r.stdout.decode('utf-8-sig'));out['jobs'][name]=row
out['DATA_preparer_validation']=json.loads((b/'controls/windows-data-replay-preparation-validation-a1/terminal.json').read_bytes())
print(json.dumps(out,allow_nan=False))
