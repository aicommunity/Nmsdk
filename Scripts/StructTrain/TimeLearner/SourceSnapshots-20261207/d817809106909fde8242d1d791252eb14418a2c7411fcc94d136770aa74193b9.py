from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib
N=Path('C:/Projects/TimeLearnerWorker/jobs/win14-inhibition-classicrs-segei-recognition-20261203-r1/Classic-Rs-Gen-segment_ei-Test/native')
out=[]
for p in sorted(N.glob('trial-*.json')):
 v=json.loads(p.read_bytes())
 if v.get('label')=='target':
  small={k:(x if not isinstance(x,(list,dict))or isinstance(x,list)and len(x)<=20 else {'kind':type(x).__name__,'length':len(x),'keys':list(x)if isinstance(x,dict)else None})for k,x in v.items()}
  raw=p.read_bytes();out.append(dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),trial=small))
print(json.dumps(dict(targets=out,trial_files=len(list(N.glob('trial-*.json'))))))
'''
r=remote('ClassicRs-SegEI-actual-target-timing','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')
(T/'tl-ClassicRs-SegEI-actual-target-timing-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
