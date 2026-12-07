from pathlib import Path
import sys,os,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,base64,hashlib
F=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-inhibition-ClassicNs-retained-Train-full-audit-20261203-r1');r={}
for n in ('full-primary-audit.json','terminal.json'):
 p=F/n;raw=p.read_bytes();r[n]=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
print(json.dumps(r))
'''
r=remote('M40-ClassicNs-full-audit-Git-carrier-input','4',s);O=T/'tl-M40-ClassicNs-audit-Git-carrier-20261203';O.mkdir()
for n,rec in r.items():
 raw=base64.b64decode(rec.pop('base64'),validate=True);assert len(raw)==rec['size']and hashlib.sha256(raw).hexdigest()==rec['sha256'];(O/n).write_bytes(raw)
(O/'original-records.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
