from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,traceback,hashlib
try:
 b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-measured-count-stopped-baseline-k1';o=b/'jobs/windows-measured-count-stopped-baseline-k1'
 def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 out=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=o.name,output_exists=o.exists())
 for n in ('owner.json','state.json','prepare-result.json','proposal.json','orchestration-terminal.json','orchestration-exception.json','audit-result.json'):
  p=c/n
  if p.exists():out[n]=json.loads(p.read_bytes())
 for n in ('terminal.json','exception.json','process-result.json'):
  p=o/n
  if p.exists():out['output/'+n]=json.loads(p.read_bytes())
 for stage in ('prepare','audit'):
  for n in ('owned-process.json','result.json'):
   p=c/(stage+'-process')/n
   if p.exists():out[stage+'/'+n]=json.loads(p.read_bytes())
 p=o/'native/execution.json'
 if p.exists():
  e=json.loads(p.read_bytes());out['native_execution']={k:e.get(k) for k in ('execution','validity','reason','operation','sha256','model_revision')}
 out['native_observation_files']=sum(1 for p in (o/'native').glob('observation-*.json'))
 for p in (c/'prepare-process/stderr.log',c/'executor-stderr.log',c/'audit-process/stderr.log'):
  if p.exists() and p.stat().st_size:
   with p.open('rb') as f:f.seek(max(0,p.stat().st_size-3500));out[str(p.relative_to(c))]=f.read().decode(errors='replace')
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
