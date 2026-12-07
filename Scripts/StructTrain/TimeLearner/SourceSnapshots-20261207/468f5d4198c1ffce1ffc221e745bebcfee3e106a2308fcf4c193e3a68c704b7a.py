from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])))
from tl_remote_api_20261130 import remote
w=r'''from pathlib import Path
import json,hashlib
B=Path('D:/Projects/TimeLearnerWorker');j='win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3';C=B/'controls'/j;O=B/'readbacks'/j;rows={}
for root in[C,O]:
 if not root.is_dir():continue
 for p in root.glob('*.json'):
  if p.name not in['owner.json','failure.json','terminal.json','reader-terminal.json','preflight.json'] and not p.name.startswith('progress-'):continue
  raw=p.read_bytes();rows[str(p.relative_to(B))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=json.loads(raw))
print(json.dumps(rows))
'''
e=r'''from pathlib import Path
import json,subprocess
j='timelearner-Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6.service';r=subprocess.run(['journalctl','-k','--since','2026-12-01 09:59:00','--until','2026-12-01 10:10:00','--no-pager'],capture_output=True,text=True,timeout=10);lines=[x for x in r.stdout.splitlines()if any(k in x.lower()for k in['python','oom','killed','segfault','trap','memory'])];print(json.dumps(dict(systemd=subprocess.check_output(['systemctl','--user','show',j,'-p','MemoryMax','-p','MemoryHigh','-p','MemorySwapMax','-p','OOMPolicy'],text=True),kernel=lines,kernel_stderr=r.stderr)))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for name,f in [('Win8',pool.submit(remote,'Win8-independent88-live-20261201','8',w,'C:/Python313/python.exe')),('Elder',pool.submit(remote,'Elder-r6-memory-diagnostics-20261201','11',e))]:
  try:print(json.dumps(dict(worker=name,result=f.result()),indent=2))
  except Exception as exc:print(json.dumps(dict(worker=name,error=repr(exc))))
