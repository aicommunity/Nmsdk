from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,hashlib,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');rows=[]
for job in['M40-ClassicRs-AsymRm-Cpair-full-primary-audit-20261201-r2','M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2']:
 row=dict(job=job,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+job+'.service','-p','MainPID','-p','ActiveState','-p','SubState'],text=True),files={})
 for root in[B/'readbacks'/job,B/'readbacks'/(job+'-prepare')]:
  for name in ['failure.json','terminal.json','progress.json']:
   p=root/name
   if p.is_file():
    raw=p.read_bytes();v=json.loads(raw);v={k:x for k,x in v.items()if k not in['receipt','source_closure','proof']};row['files'][str(p.relative_to(B))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
 rows.append(row)
p=Path('/media/user/Data/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3-reader.json');raw=p.read_bytes();print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows,reader_catalogue=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),receipt=json.loads(raw)))))
'''
r=remote('M40-new-audit-and-independent88-receipt-20261201','17',s,timeout=60);print(json.dumps(r,indent=2))
