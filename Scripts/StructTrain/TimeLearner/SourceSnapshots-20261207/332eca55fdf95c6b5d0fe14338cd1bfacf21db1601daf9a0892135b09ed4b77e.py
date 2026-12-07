from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
B=Path(BASE);arc=Path(ARCHIVE);rows={}
for path in PATHS:
 p=Path(path);raw=p.read_bytes();v=json.loads(raw);rows[path]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=v)
timings={}
for path in TIMINGS:
 p=Path(path);v=json.loads(p.read_bytes());timings[path]=dict(file=dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()),target=[r for r in v['trials']if r['label']=='target'])
print(json.dumps(dict(records=rows,timings=timings)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor','/media/user/Data/Nmsdk-StructTrainExpArchive',['/media/user/Data/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/M40-Classic-Branch-new-negative-panels-16-gallery-20261201.json'],['/media/user/Data/TimeLearnerRefactor/readbacks/M40-Classic-Branch-new-negative-panels-16-gallery-20261201/'+n+'-timing.json'for n in ['classic-new-foils','branch-new-foils']]),('Jump12','12','/home/user/Nmsdk-experiments','/mnt/disk4tb/Nmsdk-StructTrainExpArchive',['/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/Jump12-BranchRs-retained-embedded-measurements-scope-audit-20261201-r2.json'],[])]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 pending=[(n,pool.submit(remote,n+'-gallery-and-embedded-audit-cycle7-20261201',ip,s.replace('BASE',repr(b)).replace('ARCHIVE',repr(a)).replace('PATHS',repr(p)).replace('TIMINGS',repr(t))))for n,ip,b,a,p,t in tasks]
 for n,f in pending:
  v=f.result();print(json.dumps(dict(worker=n,records=[dict(path=p,file=r['file'],kind=r['value']['kind'])for p,r in v['records'].items()],targets=v['timings'])))
