from pathlib import Path
from datetime import datetime,timezone
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');out=dict(observed_utc=datetime.now(timezone.utc).isoformat())
 for name in ('windows-measured-count-stopped-baseline-k1','windows-measured-count-stopped-threshold-k1'):
  c=b/'controls'/name;o=b/'jobs'/name;v={}
  for n in ('owner.json','state.json','orchestration-terminal.json','orchestration-exception.json','baseline-closure.json','preparation-result.json'):
   p=c/n
   if p.exists() and p.stat().st_size<65536:v[n]=json.loads(p.read_bytes())
  for n in ('terminal.json','exception.json','process-result.json'):
   p=o/n
   if p.exists() and p.stat().st_size<65536:v['output/'+n]=json.loads(p.read_bytes())
  p=o/'process/owned-process.json'
  if p.exists():v['native_owner']=json.loads(p.read_bytes())
  events=o/'native.events-log'
  if events.exists():v['event_files']=[dict(name=str(p.relative_to(events)),bytes=p.stat().st_size) for p in sorted(events.rglob('*')) if p.is_file()][-8:]
  out[name]=v
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
