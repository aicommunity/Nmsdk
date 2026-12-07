from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Jump12-L8-complete-available-primary-publish-20261203-r1';r={}
for n in ('failure.json','terminal.json','progress.json','source_import_baseline_threshold-published.json','confirmation_Test_and_readers-published.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('L8-primary-live-first-check','12',s);(T/'tl-L8-primary-live-first-check-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r)[:4200])
