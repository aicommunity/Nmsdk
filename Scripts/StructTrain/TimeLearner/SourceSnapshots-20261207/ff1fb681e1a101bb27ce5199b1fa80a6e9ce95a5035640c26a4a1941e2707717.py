from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
w=r'''from pathlib import Path
import json,datetime
B=Path('D:/Projects/TimeLearnerWorker');out={}
for j in ['branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201','classic-rs-con-actual-primary-win8-20261201']:
 root=B/'controls'/j;out[j]={n:json.loads((root/n).read_bytes())for n in ['failure.json','progress.json','terminal.json']if(root/n).is_file()}
print(json.dumps(out))
'''
m=r'''from pathlib import Path
import json,datetime,hashlib
B=Path('/media/user/Data/TimeLearnerRefactor');S=B/'readbacks/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2';rows={}
for p in S.rglob('*.json'):
 if p.name not in ['terminal.json','failure.json','threshold-proposal.json','recognition-result.json','progress.json']:continue
 if p.stat().st_size>100000:continue
 v=json.loads(p.read_bytes());v={k:x for k,x in v.items()if k not in ['receipt','source_closure','proof']};rows[str(p.relative_to(S))]=v
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=rows)))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for n,f in [('Win8',pool.submit(remote,'Win8-new-BranchNs-and-COn-catalogue-cycle2-20261201','8',w,'C:/Python313/python.exe')),('M40',pool.submit(remote,'M40-new-actual-recognition-cases-cycle2-20261201','17',m))]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
