import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json
from pathlib import Path
B=Path('D:/Projects/TimeLearnerWorker');r=dict(base_exists=B.exists())
if B.exists():
 r['base_children']=[p.name for p in B.iterdir()]
 for name in ['readbacks','requests','sdks','SDKs','builds','private-sdks','sources']:
  d=B/name
  if d.is_dir():r[name]=[p.name for p in d.iterdir()][-35:]
print(json.dumps(r))
'''
r=remote('Win8-matched-physical-executor-inventory-20261204','8',s,py='C:/Python313/python.exe',timeout=50);(T/'tl-Win8-matched-executor-inventory-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
