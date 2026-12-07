from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs=[('archive4','4','/home/user/Nmsdk-experiments','Worker4-ClassicNs-cadence32-primary-Data2-20261202'),('snapshot12','12','/home/user/Nmsdk-experiments','Jump12-physical-before-history-native10-20261202-r4')]
def one(t):
 name,ip,b,j=t
 s='B='+repr(b)+'\nJ='+repr(j)+'\n'+'''from pathlib import Path
import json,subprocess
B=Path(B);O=B/'readbacks'/J;P=B/'readbacks'/(J+'-prepare');out={}
for root in (O,P):
 for n in ['failure.json','terminal.json','tests.json','main-reservation.json','reservations.json','snapshot/compile-result.json','snapshot/terminal.json']:
  f=root/n
  if f.exists():
   x=json.loads(f.read_bytes());out[root.name+'/'+n]={k:v for k,v in x.items()if k not in ('resources','traceback','manifest','members')}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
for n in ['worker.log','tests.log','snapshot/compile.log']:
 f=(P if n=='tests.log' else O)/n
 if f.exists():out[n]=f.read_bytes()[-2000:].decode(errors='replace')
print(json.dumps(out))
'''
 try:return dict(name=name,observation=remote('active-archive-and-snapshot-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,error=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:values=list(pool.map(one,jobs))
(T/'tl-active-archive-and-snapshot-20261202.json').write_text(json.dumps(values,indent=2)+'\n','utf8')
for x in values:print(json.dumps(x))
