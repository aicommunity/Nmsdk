import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,xml.etree.ElementTree as ET
from pathlib import Path
W=Path('/home/user/TimeLearnerCadenceOutputs/M40-legacy-growth-routing-original-reproduction-20261204-r1/regression');out={}
for mode in ['Ns','Rs']:
 d=W/'native/legacy-growth-routing'/mode
 out[mode]=[]
 for p in d.glob('routing-*.json'):
  x=json.loads(p.read_bytes());out[mode].append(dict(file=p.name,time=x['model_time'],expected=x['expected'],actual=x['actual'],extra=x['extra'],missing=x['missing'],identity_keys=list(x['identity']),diagnostics=x['identity'].get('diagnostics'),valid=x['identity']['valid']))
out['junit']=ET.tostring(ET.parse(W/'native.xml').getroot(),encoding='unicode')[-7000:]
print(json.dumps(out))
'''
r=remote('legacy-growth-fixture-diagnostics-20261204','17',s,timeout=50);(T/'tl-legacy-growth-fixture-diagnostics-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
