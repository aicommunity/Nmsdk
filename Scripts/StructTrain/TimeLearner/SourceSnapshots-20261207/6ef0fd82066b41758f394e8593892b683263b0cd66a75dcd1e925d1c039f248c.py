from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');job='m40-core12-classic-ns-gen-gallery-20261203';O=B/'readbacks'/job;r={}
for f in ['terminal.json','failure.json','owner.json','progress.json']:
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','LoadState','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(r))
'''
r=remote('core12-first-gallery-current-20261203','17',s,timeout=45);(T/'tl-core12-first-gallery-current-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in r.items()if k!='terminal.json'}));
if 'terminal.json'in r:print(json.dumps(r['terminal.json'])[:4000])
