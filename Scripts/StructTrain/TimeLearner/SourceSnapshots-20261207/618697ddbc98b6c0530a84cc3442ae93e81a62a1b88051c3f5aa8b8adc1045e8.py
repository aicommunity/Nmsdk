from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.fleet_status import collect,WORKERS
script='''from pathlib import Path
import json,subprocess,hashlib,datetime
B=Path(BASE);rows=[]
for j in JOBS:
 O=B/'readbacks'/j;C=B/'requests'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['terminal.json','failure.json','launch-failure.json','tests.json','progress.json']:
  p=O/name
  if p.is_file():
   raw=p.read_bytes();v=json.loads(raw);v={k:x for k,x in v.items()if k not in ['log','rows','receipt','traceback','cache','source_snapshot']};row['files'][name]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=v)
 row['case_results']=len(list(O.glob('*-result.json')))if O.exists()else 0
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['classic-rs-tau-cquarter-cadence32-m40-20261201']),('Jump12','12','/home/user/Nmsdk-experiments',['branch-rs-tau-cquarter-cadence32-jump12-20261201']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-Cpair-48-complete-primary-20261201','Worker4-recorded-LT-publication-channel-gate-20261201']),('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8'])]
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),fleet=[],jobs=[])
with concurrent.futures.ThreadPoolExecutor(8)as pool:
 fs={pool.submit(collect,w):('fleet',w[0])for w in WORKERS}
 fs.update({pool.submit(remote,n+'-cycle9-20261201',ip,script.replace('BASE',repr(b)).replace('JOBS',repr(jobs))):('jobs',n)for n,ip,b,jobs in tasks})
 for f in concurrent.futures.as_completed(fs):
  kind,n=fs[f]
  try:
   v=f.result();out[kind].append(dict(worker=n,result=v))
   if kind=='fleet':
    o=v.get('observation',{});print(json.dumps(dict(worker=n,access=v.get('access'),activity=v.get('activity'),native=v.get('native_processes'),disk_free_GiB=round(o.get('disk',{}).get('free_bytes',0)/1024**3,3),controllers=[dict(pid=x['pid'],directory=x['directory'],progress=x.get('progress'))for x in o.get('live_recorded_controllers',[])])))
   else:print(json.dumps(dict(worker=n,jobs=v)))
  except Exception as e:out[kind].append(dict(worker=n,error=repr(e)));print(json.dumps(dict(worker=n,kind=kind,error=repr(e))))
(T/'tl-current-cycle9-20261201.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
