from pathlib import Path
import json,os
x=json.loads((Path(os.environ['TEMP'])/'tl-cleanup-server-11-inventory-20261206.json').read_bytes())['inventory'];out=[]
for r in x['roots']:
 for e in r.get('entries',[]):
  if Path(e['path']).name.startswith('build-'):out.append((e['path'],round(e['allocated_bytes']/1024**3,3)))
print(json.dumps(sorted(out,key=lambda x:x[1],reverse=True)[:12]))
