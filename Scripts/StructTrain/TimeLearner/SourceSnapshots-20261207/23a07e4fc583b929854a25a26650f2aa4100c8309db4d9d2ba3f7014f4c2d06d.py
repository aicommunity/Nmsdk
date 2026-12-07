from pathlib import Path
from datetime import datetime,timezone
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');out=dict(observed_utc=datetime.now(timezone.utc).isoformat())
 for name in ('windows-count-stopped-baseline-a1','windows-count-stopped-threshold-a1','windows-measured-count-decision-build-a4'):
  o=b/'jobs'/name;files=[(p.stat().st_size,p.relative_to(o).as_posix()) for p in o.rglob('*') if p.is_file()];out[name]=dict(bytes=sum(a for a,n in files),files=len(files),largest=sorted(files,reverse=True)[:12])
 c=b/'controls/windows-count-calibration-and-decision-primary-collection-a1';v=json.loads((c/'process-result.json').read_bytes());out['failed_collection_process']={k:v.get(k) for k in ('execution','returncode','all_processes_closed','reason')}
 for name in ('windows-count-recognition-physical-export-a1','windows-count-recognition-physical-replay-a1'):
  o=b/'jobs'/name;c=b/'controls'/name;out[name]={}
  for root in (o,c):
   for n in ('terminal.json','exception.json','process-result.json'):
    p=root/n
    if p.exists():out[name][('output/' if root==o else 'control/')+n]=json.loads(p.read_bytes())
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
