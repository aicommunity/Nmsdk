from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments');S=B/'readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201';out=[]
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 P=S/profile/'train';rows={}
 for name in ['native/train_stopped_summary.json','job.json','native/job.json','run-manifest.json','../terminal.json']:
  p=P/name
  if p.is_file():
   if p.stat().st_size>=8*1024**2:
    rows[name]=dict(path=str(p),size=p.stat().st_size,content_not_read='exceeds bounded metadata read');continue
   raw=p.read_bytes()
   v=json.loads(raw);rows[name]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),keys=list(v),value=v if name.endswith('summary.json')or name.endswith('terminal.json')else {k:x for k,x in v.items()if k in ['limits','controller','training','search','configuration','operation','execution','validity','reason','parameters','training_outcome']})
 out.append(dict(profile=profile,files=rows))
print(json.dumps(out))
'''
v=remote('Worker4-Ns-training-limits-20261201','4',s);print(json.dumps(v))
