from pathlib import Path
import json,sys,subprocess
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-large-Branch-DATA3-local-import-di7';p=c/'supervisor.log'
r=dict(log_bytes=p.stat().st_size if p.exists()else None)
if p.exists():
    raw=p.read_bytes()[-8000:];r['log_tail']=raw.decode('utf-16',errors='replace')if raw.count(b'\x00')>len(raw)//8 else raw.decode('utf-8',errors='replace')
for n in ('request.json','exception.json'):
    p=c/n
    if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
