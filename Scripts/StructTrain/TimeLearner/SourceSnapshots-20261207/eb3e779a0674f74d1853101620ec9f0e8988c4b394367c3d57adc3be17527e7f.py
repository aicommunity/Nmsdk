from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
jobs={}
for j in ['Jump12-long-balanced-parallel7-admission-20261201','branch-rs-balanced-long16-parallel7-jump12-20261201']:
 O=B/'readbacks'/j;C=B/'requests'/j;files={}
 for name in ['tests.json','terminal.json','failure.json','progress.json']:
  p=O/name
  if p.is_file():files[name]=dict(record=file_record(p),value={k:x for k,x in json.loads(p.read_bytes()).items()if k not in ['cases','trials','results']})
 groups=[]
 for P in O.glob('*/run/process/contained'):
  if(P/'owned-unit.json').is_file():
   state=inspect(P)
   if not state['all_processes_closed']:groups.append(dict(binding=state['binding'],memory_max=state.get('memory_max')))
 jobs[j]=dict(files=files,live_Native=groups,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','InvocationID','-p','ActiveState'],text=True))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=jobs)))
'''
print(json.dumps(remote('Jump12-long7-and-admission-current-20261201','12',s,timeout=60),ensure_ascii=False))
v=json.loads(json.loads((T/'tl-cycle-BranchRs-closed-balanced-short16-20261201-20261130.json').read_bytes())['stdout'])
rows=[]
for r in v['cases']:
 target=next(t for t in r['timing']['trials']if t['label']=='target')
 foils=[dict(sample_id=t['sample_id'],position=t['presentation_index']+1,latency=t['spike_times_from_last_input'])for t in r['timing']['trials']if t['label']=='foil'and t['native_spike_times']]
 rows.append(dict(case_id=r['case_id'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},target_position=r['design']['target_position']+1,target_predecessor=r['design']['target_predecessor'],target_latencies=target['spike_times_from_last_input'],foils=foils))
print(json.dumps(dict(balanced_short16_cases=len(rows),cases_with_foil_FP=sum(r['counts']['FP']>0 for r in rows)),ensure_ascii=False))
