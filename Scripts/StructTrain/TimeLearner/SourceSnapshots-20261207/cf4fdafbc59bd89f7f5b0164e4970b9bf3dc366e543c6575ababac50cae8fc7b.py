from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
LIN=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path(p['base']);sys.path.insert(0,str(B/p['actor']))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
v=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();O=Path(p['output']);cases=[]
for path in sorted(O.glob('*-result.json')):
 r=json.loads(path.read_bytes());cases.append(dict(case_id=r.get('phase',r.get('case_id')),execution=r.get('execution'),validity=r.get('validity'),counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},record=file_record(path)))
if not cases:
 for path in sorted(O.glob('*/terminal.json')):
  r=json.loads(path.read_bytes());cases.append(dict(case_id=r.get('phase',r.get('case_id')),execution=r.get('execution'),validity=r.get('validity'),counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},record=file_record(path)))
files={}
for name in ['terminal.json','failure.json','progress.json']:
 path=O/name
 if path.is_file():files[name]=dict(record=file_record(path),value={k:x for k,x in json.loads(path.read_bytes()).items()if k not in ['cases','results','trials','traceback']})
active=[]
for l in v['leases']:
 if l['state']=='held':active.append(dict(job_id=l['job_id'],demands=l.get('demands'),owner=l.get('owner'),resources=l.get('resources')))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),capacity=v.get('capacity'),reserved=v.get('reserved'),available=v.get('available'),held=active,completed_cases=cases,files=files,new_Native_calls=0)))
'''
tasks=[('Elder','11',dict(base='/home/user/timelearner-refactor',actor='operators/generated-json-197819aee79e-20261201',output='/home/user/timelearner-refactor/readbacks/Elder-ClassicNs-quarter-length8-pair-20261201-r2')),
 ('M40','17',dict(base='/media/user/Data/TimeLearnerRefactor',actor='operators/frozen-cadence-ce8ec986e414-20261201',output='/media/user/Data/TimeLearnerRefactor/readbacks/classic-rs-tau-cquarter-cadence32-m40-20261201')),
 ('Jump12','12',dict(base='/home/user/Nmsdk-experiments',actor='operators/frozen-cadence-91d2b4f25720-20261201',output='/home/user/Nmsdk-experiments/readbacks/branch-rs-balanced-long16-parallel7-jump12-20261201')),
 ('Worker4','4',dict(base='/home/user/Nmsdk-experiments',actor='operators/publication-LT-67050207245b-20261201',output='/home/user/Nmsdk-experiments/readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201'))]
def collect(t):
 n,ip,p=t
 try:return dict(name=n,access='ok',observation=remote('parallel-reservations-'+n+'-20261202',ip,'p='+repr(p)+'\n'+LIN,timeout=60))
 except Exception as e:return dict(name=n,access='failed',reason=str(e))
with ThreadPoolExecutor(max_workers=4)as pool:rows=list(pool.map(collect,tasks))
(T/'tl-parallel-reservations-current-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(r);continue
 v=r['observation'];print(json.dumps(dict(name=r['name'],capacity=v['capacity'],reserved=v['reserved'],completed=len(v['completed_cases']),files=v['files'],held=[dict(job_id=l['job_id'],demands=l['demands'])for l in v['held']]),ensure_ascii=False))
