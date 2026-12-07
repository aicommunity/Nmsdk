from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-retained-physical-export-a1');r={}
for n in ('prepare-process/stdout.log','prepare-process/stderr.log','prepare-process/result.json','terminal.json','restoration.json'):
 p=b/n
 if p.is_file():
  with p.open('rb') as f:f.seek(max(0,p.stat().st_size-14000));raw=f.read(14000)
  r[n]=raw.decode('utf-8',errors='replace')
r['restored_exists']=(b/'restored/s10-single-complete-sweep-branch-elder-a3/branch/native/train_stopped_state.json').is_file()
print(json.dumps(r))
