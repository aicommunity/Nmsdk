from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime,hashlib
B=Path(p['base']);O=B/'readbacks'/p['job'];C=B/'requests'/p['job'];files={}
for path in [C/'startup-or-operation-failure.json',C/'preflight-tests.json',C/'original-refusal.json',O/'failure.json',O/'terminal.json',O/'restoration.json',O/'independent-reader.json',O/'baseline/configure-result.json',O/'baseline/compile-result.json',O/'candidate/compile-result.json']:
 if path.is_file():
  v=json.loads(path.read_bytes());files[str(path.relative_to(B))]={k:x for k,x in v.items()if k not in['cases','trials','results','traceback','omitted_redundant_aliases']}
  files[str(path.relative_to(B))]['_file_record']=dict(path=str(path),size=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
  if'traceback'in v:files[str(path.relative_to(B))]['traceback_tail']=v['traceback'][-1600:]
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job']+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True).splitlines());kernel=None
if state['MainPID']!='0':
 z=Path('/proc',state['MainPID']);kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(z/'status').read_text().splitlines()if l.split(':',1)[0]in['Name','State','VmRSS','VmHWM']}if z.exists()else None
progress={}
if p.get('cache'):
 cache=Path(p['cache']);progress=dict(prepared=(cache/'prepared/sources.json').is_file(),soma_PNG=len(list((cache/'soma-figures').glob('*.png'))),LT_PNG=len(list((cache/'LT-figures').glob('*.png'))))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=state,kernel=kernel,files=files,progress=progress,new_Native_calls=0)))
'''
tasks=[('M40-balanced-short16-reader','17',dict(base='/media/user/Data/TimeLearnerRefactor',job='M40-BranchRs-balanced-short16-independent-gallery-20261202-r2',cache='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/M40-BranchRs-balanced-short16-independent-gallery-20261202-r2')),
 ('Jump12-observer-pair','12',dict(base='/home/user/Nmsdk-experiments',job='Jump12-observer-sdk-pair-20261202'))]
def get(t):
 n,ip,p=t
 try:return dict(name=n,access='ok',observation=remote(n+'-current-20261202',ip,'p='+repr(p)+'\n'+s,timeout=60))
 except Exception as e:return dict(name=n,access='failed',reason=str(e))
with ThreadPoolExecutor(2)as pool:rows=list(pool.map(get,tasks))
(T/'tl-closed-study-followups-current-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(rows,ensure_ascii=False))
