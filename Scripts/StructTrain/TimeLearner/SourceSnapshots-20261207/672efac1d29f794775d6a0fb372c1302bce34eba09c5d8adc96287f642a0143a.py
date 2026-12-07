from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');job='m40-core12-reader-receipt-20261203';O=B/'readbacks'/job;r={}
for f in ['terminal.json','failure.json','owner.json','reservations.json','worker.log']:
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())if p.suffix=='.json'else p.read_text()[-4000:]
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','LoadState','-p','ActiveState','-p','Result','-p','ExecMainStatus','-p','InvocationID'],text=True);r['volume_registry_names']=[p.name for p in B.glob('*gallery*sqlite3')];print(json.dumps(r))
'''
r=remote('core12-reader-receipt-current-20261203','17',s,timeout=45);(T/'tl-core12-reader-receipt-current-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
