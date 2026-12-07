from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,hashlib
B=Path('/home/user/Nmsdk-experiments');jobs=['Worker4-ClassicNs-quarter-frozen-cadence-preflight-20261201','Worker4-recorded-LT-publication-channel-gate-20261201'];out={}
for j in jobs:
 O=B/'readbacks'/j;row=dict(state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['terminal.json','failure.json','tests.json','source-catalogue.json']:
  p=O/name
  if p.is_file():
   raw=p.read_bytes();row['files'][name]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=json.loads(raw))
 out[j]=row
p=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/Worker4-ClassicNs-Cpair-48-complete-primary-20261201.json');raw=p.read_bytes();out['Ns48_catalogue']=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=json.loads(raw))
print(json.dumps(out))
'''
v=remote('Worker4-preflight-and-receipts-cycle9-20261201','4',s,timeout=90)
for j,row in v.items():
 if j=='Ns48_catalogue':print(json.dumps(dict(item=j,file=row['file'],members=row['value']['members'],expanded_bytes=row['value']['expanded_bytes'])));continue
 print(json.dumps(dict(item=j,state=row['state'],files={k:dict(file=r['file'],value={a:b for a,b in r['value'].items()if a not in ['log','cache','traceback']})for k,r in row['files'].items()})))
