from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,shutil
O=Path('/media/user/Data/TimeLearnerRefactor/readbacks/M40-two-verified-COn24-reader-caches-retirement-20261203-r1');r={'disk_free':shutil.disk_usage(O).free}
for n in ('terminal.json','failure.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('M40-two-cache-retirement-readback','17',s);(T/'tl-M40-two-cache-retirement-readback-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
