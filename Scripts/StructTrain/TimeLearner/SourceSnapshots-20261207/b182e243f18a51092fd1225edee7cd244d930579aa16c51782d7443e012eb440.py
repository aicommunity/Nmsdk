from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s12='''from pathlib import Path
import sys,json,subprocess,datetime
sys.dont_write_bytecode=True;A=Path('/home/user/Nmsdk-experiments/operators/algorithm-requirements-7f6a752b1c2d-20261202');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import verify_closed_limits
B=Path('/home/user/Nmsdk-experiments');rows=[]
for j in ['Jump12-migration362-Bin402-metadata-complete-20261202','Jump12-Windows-cadence-v2-admission8-20261202']:
 O=B/'readbacks'/j;C=B/'requests'/j;r=dict(job_id=j)
 for n in ['tests.json','failure.json','terminal.json']:
  p=O/n
  if p.is_file():r[n]=dict(file=file_record(p),value=json.loads(p.read_bytes()))
 if 'terminal.json'in r:
  v=r['terminal.json']['value'];checks={}
  for k in ['tests','positive','negative','proof','process_result']:
   if k in v:
    checks[k]=file_record(Path(v[k]['path']))==v[k]
    if not checks[k]:raise ValueError('closed_output_hash_changed:'+k)
  r['terminal_bound_files_verified']=checks
  observed=inspect(O/'process/contained');verify_closed_limits(O/'process/contained',observed,512*1024**2)
  r['child_kernel_limits_verified']=True;r['child_closed']=observed['all_processes_closed'];r['child_binding']=observed['binding']
 r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
 rows.append(r)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows)))'''
s17='''from pathlib import Path
import json,subprocess,datetime,hashlib
B=Path('/media/user/Data/TimeLearnerRefactor');j='M40-platform-baseline8-closed-recovery-design30-20261202';O=B/'readbacks'/j;r={}
for n in ['terminal.json','failure.json','tests.json','baseline-comparison.json','progress.json']:
 p=O/n
 if p.exists():
  raw=p.read_bytes();v=json.loads(raw);r[n]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=v)
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),recovery=r)))'''
with concurrent.futures.ThreadPoolExecutor(2)as e:
 tasks={e.submit(remote,'closed-admission-migration','12',s12):'closed',e.submit(remote,'platform-recovery-final','17',s17):'M40'}
 for f in concurrent.futures.as_completed(tasks):
  name=tasks[f];r=f.result();(T/('tl-'+name+'-proof-20261202.json')).write_text(json.dumps(r,indent=2),'utf8')
  if name=='closed':
   print(json.dumps({name:[dict(job=x['job_id'],tests=x.get('tests.json',{}).get('value'),terminal='terminal.json'in x,failed=x.get('failure.json',{}).get('value'),unit=x['unit'])for x in r['rows']]}))
  else:print(json.dumps({name:{k:(v.get('value')if k!='baseline-comparison.json'else {a:b for a,b in v['value'].items()if a!='files'})if type(v)is dict else v for k,v in r['recovery'].items()}}))
