from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,sys,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matrix-python-guard89-0a0d-20261129';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.linux_count_training import launch
j='stockpsi10-ns-branch-m40-20261130';O=B/'readbacks'/j;C=B/'requests'/j;N=O/'train/native';load=lambda p:json.loads(p.read_bytes());closures={k:inspect(p)for k,p in [('controller',B/'readbacks'/(j+'-controller')/'process/contained'),*[(x,O/x/'process/contained')for x in ['preflight','factor-preflight','train']]]};assert all(x['all_processes_closed']for x in closures.values());t=load(O/'terminal.json');s=load(N/'train_stopped_summary.json');h=s['historical_summary'];origin=dict(training_outcome=t['training_outcome'],completed_boundary=False,model_revision=s['actual_model_revision'],actual_model_epoch=s['model_epoch'],counters=h['composite_counters'],parameters=s['parameters'],reason=s['reason'],files={k:file_record(p)for k,p in dict(package=N/'train_stopped_state.json',summary=N/'train_stopped_summary.json',execution=N/'execution.json',job=O/'job.json',original_job=C/'original-job.json',initial=C/'initial-state.json',runtime=C/'runtime.json').items()},native_closure=closures['train'],controller_closure=closures['controller'],preflight_closures={k:closures[k]for k in ['preflight','factor-preflight']},all_preflight_groups_closed=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat());nextjob='stockgen-ns-branch-geometry2-m40-20261130';nextresult=launch(B/'requests'/nextjob/'request.json');print(json.dumps(dict(closed_terminal=t,origin=origin,next_dispatch=nextresult)))
'''
s8=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');r=[]
for p in(B/'controls').iterdir():
 if 'branchpsi10'in p.name.lower()and(p/'controller-terminal.json').is_file():
  v=json.loads((p/'controller-terminal.json').read_bytes());r.append(dict(directory=str(p),terminal=v,source_archives=[str(x)for x in p.glob('*archive*.json')]))
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'m40-branch12-terminal-and-next-geometry','17',s):'M40',e.submit(remote,'win8-BranchRsPSI10-source-inventory','8',s8,py='C:/Python313/python.exe'):'Win8'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result()
  if k=='M40':print(k,json.dumps(v)[:4000]);(T/'timelearner-M40-BranchNsPSI10-origin-20261130.json').write_text(json.dumps(v['origin'],indent=2)+'\n','utf8')
  else:print(k,[(x['directory'],x['terminal']['execution'])for x in v])
