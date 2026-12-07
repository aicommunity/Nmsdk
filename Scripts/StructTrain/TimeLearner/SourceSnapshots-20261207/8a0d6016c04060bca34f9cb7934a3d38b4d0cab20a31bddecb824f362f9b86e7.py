from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs=[('Elder-geometry8','11','/home/user/timelearner-refactor','Elder-ClassicNs-quarter-geometry8-only-20261202'),('Worker4-cadence32','4','/home/user/Nmsdk-experiments','classic-ns-tau-cquarter-cadence32-worker4-20261201'),('M40-archive-queue','17','/media/user/Data/TimeLearnerRefactor','M40-ClassicRs-balanced-short16-split-Data2-archive-20261202-prepare')]
def one(t):
 name,ip,base,job=t
 script='p='+repr(dict(base=base,job=job))+'\n'+r'''from pathlib import Path
import json,datetime,subprocess
O=Path(p['base'])/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for name in ['terminal.json','failure.json','progress.json']:
 f=O/name
 if f.is_file():
  q=json.loads(f.read_bytes());out[name]={k:v for k,v in q.items()if k not in ['source','cases','rows','results','trials','traceback','source_inventory']}
  if name=='terminal.json'and type(q.get('rows'))is list:out['case_counts']=[dict(phase=r.get('phase',r.get('case_id')),execution=r.get('execution'),validity=r.get('validity'),counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']})for r in q['rows']]
out['result_files']=len(list(O.glob('*-result.json')))
if(O/'owner.json').is_file():
 owner=json.loads((O/'owner.json').read_bytes());proc=Path('/proc')/str(owner['pid']);out['owner_pid']=owner['pid'];out['owner_handle_present']=proc.exists()
 if proc.exists():out['owner_start_ticks']=(proc/'stat').read_text().rsplit(') ',1)[1].split()[19]
print(json.dumps(out))
'''
 try:return dict(name=name,access='ok',observation=remote('closed-current-'+name+'-20261202',ip,script,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,jobs))
(T/'tl-closed-science-current-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
