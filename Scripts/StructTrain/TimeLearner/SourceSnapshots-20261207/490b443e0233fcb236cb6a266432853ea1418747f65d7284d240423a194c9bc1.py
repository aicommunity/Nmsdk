from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs=[('M40','17','/media/user/Data/TimeLearnerRefactor','classic-rs-balanced-long16-parallel4-refresh-m40-20261202'),('Jump12','12','/home/user/Nmsdk-experiments','classic-ns-geometry8-native-eval-jump12-20261202')]
def one(t):
 name,ip,b,j=t
 s='B='+repr(b)+'\nJ='+repr(j)+'\n'+'''from pathlib import Path
import datetime,json,subprocess
O=Path(B)/'readbacks'/J
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['progress.json','terminal.json','failure.json']:
 f=O/n
 if f.is_file():
  q=json.loads(f.read_bytes());out[n]={k:v for k,v in q.items()if k not in ['source','traceback','cases','trials','results']}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
out['completed_result_files']=len(list(O.glob('*-result.json')))
print(json.dumps(out))
'''
 try:return dict(name=name,observation=remote('parallel-active-fresh-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,error=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:out=list(pool.map(one,jobs))
(T/'tl-parallel-active-fresh-20261202.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
for r in out:print(json.dumps(r,ensure_ascii=False))
