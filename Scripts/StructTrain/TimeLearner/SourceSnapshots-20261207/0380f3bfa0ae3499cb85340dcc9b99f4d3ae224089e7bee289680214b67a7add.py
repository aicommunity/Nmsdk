from pathlib import Path
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');name='windows-count-calibration-and-decision-primary-collection-a1';c=b/'controls'/name;o=b/'jobs'/name;out=dict(job=name)
 for n in ('owner.json','terminal.json','exception.json','process-result.json'):
  p=c/n
  if p.exists():out[n]=json.loads(p.read_bytes())
 for n in ('owned-process.json','result.json'):
  p=c/'process'/n
  if p.exists():out['process/'+n]=json.loads(p.read_bytes())
 p=o/'collection-result.json'
 if p.exists():out['collection']=json.loads(p.read_bytes())
 p=o/'primary-bundle/primary.tar.xz'
 if p.exists():out['archive_bytes_present']=p.stat().st_size
 for n in ('stderr.log',):
  p=c/'process'/n
  if p.exists() and p.stat().st_size:out['worker_stderr_tail']=p.read_bytes()[-3000:].decode(errors='replace')
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
