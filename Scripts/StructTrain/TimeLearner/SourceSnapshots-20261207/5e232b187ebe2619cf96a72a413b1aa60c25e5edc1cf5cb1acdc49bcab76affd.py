from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
win=r'''from pathlib import Path
import json,datetime
B=Path('C:/Projects/TimeLearnerWorker');job='classic-rs-quarter-budget32-cold-win14-20261201'
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for role in ['controls','jobs']:
 D=B/role/job;row=dict(files=[p.name for p in D.iterdir()]if D.is_dir()else[])
 for name in ['terminal.json','failure.json','progress.json','result.json']:
  p=D/name
  if p.is_file():
   q=json.loads(p.read_bytes());row[name]={k:v for k,v in q.items()if k not in ['model','SourceModelData','cases','trials','traceback','source_inventory','execution_source','inventory','results']}
 out[role]=row
print(json.dumps(out))
'''
tests=r'''from pathlib import Path
import json,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-split-output-archive-contract26-20261202');out={}
for name in ['tests.json','terminal.json','failure.json']:
 p=O/name
 if p.is_file():
  q=json.loads(p.read_bytes());out[name]={k:v for k,v in q.items()if k not in ['source','traceback']}
if(O/'process/stderr.log').is_file():out['stderr_tail']=(O/'process/stderr.log').read_text()[-7000:]
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-Jump12-split-output-archive-contract26-20261202','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(out))
'''
def one(t):
 name,ip,script,py=t
 try:return dict(name=name,access='ok',observation=remote('current-'+name+'-20261202',ip,script,py=py,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,[('Win14-cold-result','14',win,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('archive26','12',tests,'python3')]))
(T/'tl-current-science-and-archive26-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
