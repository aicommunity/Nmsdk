from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,shutil,sys
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/split-output-archive-55405cc0632a-20261202-r2';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
job='m40-core12-reader-receipt-20261203-r2';O=B/'readbacks'/job;r={}
for f in ['terminal.json','failure.json','owner.json','reservations.json']:
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','LoadState','-p','ActiveState','-p','Result','-p','ExecMainStatus','-p','InvocationID'],text=True)
r['free_home']=shutil.disk_usage('/home/user/TimeLearnerCadenceOutputs').free;r['free_metadata']=shutil.disk_usage(B).free
r['ledgers']={n:{k:Reservations.open_existing(B/n).inspect()[k]for k in('capacity','reserved')}for n in ['resource-reservations.sqlite3','resource-reservations-cadence-os.sqlite3']}
print(json.dumps(r))
'''
r=remote('core12-receipt-and-gallery-admission-20261203','17',s,timeout=50);(T/'tl-core12-receipt-and-gallery-admission-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in r.items()if k!='reservations.json'}))
