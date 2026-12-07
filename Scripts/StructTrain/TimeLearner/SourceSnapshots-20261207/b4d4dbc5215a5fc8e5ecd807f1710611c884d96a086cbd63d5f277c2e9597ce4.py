from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');job='Worker4-ClassicNs-balanced-short16-primary-20261203';O=B/'readbacks'/job;r={}
for f in ['terminal.json','failure.json','owner.json','collection-manifest.json']:
 p=O/f
 if p.exists():
  d=json.loads(p.read_bytes());r[f]=d if f!='collection-manifest.json'else {'roots':[{'prefix':a['prefix'],'files':len(a['files'])}for a in d['roots']]}
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True);print(json.dumps(r))
'''
r=remote('ClassicNs-short16-primary-current-20261203','4',s,timeout=45);(T/'tl-ClassicNs-short16-primary-current-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
