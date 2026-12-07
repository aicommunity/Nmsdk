from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');jobs=['classic-ns-geometry8-native-eval-jump12-20261202','Jump12-physical-before-history-native10-20261202'];out=[]
for j in jobs:
 O=B/'readbacks'/j;r=dict(job_id=j)
 for n in ['progress.json','terminal.json','failure.json']:
  f=O/n
  if f.is_file():
   x=json.loads(f.read_bytes());r[n]={k:v for k,v in x.items()if k not in ['source','traceback','cases','trials','results']}
 r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True);out.append(r)
print(json.dumps(out))
'''
r=remote('physical-snapshot-and-geometry8-live-status','12',s,timeout=45);(T/'tl-physical-snapshot-and-geometry8-status-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
for x in r:print(json.dumps(x))
