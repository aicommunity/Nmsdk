from pathlib import Path
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');out={}
 for name in ('windows-measured-count-decision-build-a1','windows-measured-count-decision-build-a2'):
  c=b/'controls'/name;o=b/'jobs'/name;row={}
  for n in ('terminal.json','exception.json','process-result.json'):
   if (c/n).exists():row[n]=json.loads((c/n).read_bytes())
  for n in ('owned-process.json','result.json'):
   if (c/'process'/n).exists():row['process/'+n]=json.loads((c/'process'/n).read_bytes())
  for n in ('configure-exit.json','build-exit.json','test-exit.json','decision-result.json'):
   if (o/n).exists():row[n]=json.loads((o/n).read_bytes())
  for p in (c/'process/stderr.log',o/'configure-stdout.log',o/'configure-stderr.log',o/'build-stdout.log',o/'build-stderr.log',o/'test-stdout.log',o/'test-stderr.log'):
   if p.exists() and p.stat().st_size:
    with p.open('rb') as f:f.seek(max(0,p.stat().st_size-4500));row[str(p.relative_to(b))]=f.read().decode(errors='replace')
  out[name]=row
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
