from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,base64,hashlib
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/candidate-Branch-Rs/native');out={}
for name in ['job.json','initial-state.json']:
 raw=(D/name).read_bytes();out[name]=dict(path=str(D/name),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),data=base64.b64encode(raw).decode())
print(json.dumps(out))
'''
v=remote('Branch-Rs-cold-original-controls12','12',s);D=T/'Branch-Rs-cold-original-controls12-20261130';assert not D.exists();D.mkdir()
for name,r in v.items():
 raw=base64.b64decode(r.pop('data'),validate=True);assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];(D/name).write_bytes(raw)
(D/'origin.json').write_text(json.dumps(v,indent=2)+chr(10),'utf8');print(json.dumps(v))
