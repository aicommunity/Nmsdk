from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,base64,hashlib
B=Path('D:/Projects/TimeLearnerWorker');M=B/'readbacks/win8-report-cache-and-target-timing-gate-20261201';C=B/'controls/win8-link-complete-88-and-con24-caches-20261201';files={};states={}
for name in['continuous-rotation4-4-positive-full.png','reset-rotation4-4-positive-full.png']:
 p=M/'two-targets-figures'/name;raw=p.read_bytes();files[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
for name in ['terminal.json','failure.json','owner.json']:
 p=C/name
 if p.is_file():
  raw=p.read_bytes();states[name]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=json.loads(raw))
print(json.dumps(dict(files=files,cache_states=states)))
'''
r=remote('Win8-qualified-target-examples-and-complete-cache-result-20261201','8',s,'C:/Python313/python.exe');D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-target-timing-label-qa-a1');assert not D.exists();D.mkdir();records=[]
for name,entry in r['files'].items():
 raw=base64.b64decode(entry['base64'],validate=True);assert len(raw)==entry['bytes']and hashlib.sha256(raw).hexdigest()==entry['sha256'];p=D/name;p.write_bytes(raw);records.append(dict(path=str(p),sha256=entry['sha256'],bytes=len(raw)))
(D/'records.json').write_text(json.dumps(dict(files=records,manual_visual_QA_complete=False),indent=2)+chr(10),'utf8');print(json.dumps(dict(files=records,cache_states=r['cache_states']),indent=2))
