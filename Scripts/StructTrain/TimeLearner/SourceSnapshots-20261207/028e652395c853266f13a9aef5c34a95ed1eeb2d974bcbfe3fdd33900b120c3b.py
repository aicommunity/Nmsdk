from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,sys,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_count_training import launch
from Scripts.StructTrain.TimeLearner.runtime import file_record
j='stockgen-ns-branch-geometry2-m40-20261130';O=B/'readbacks'/j;C=B/'requests'/j;N=O/'train/native';load=lambda p:json.loads(p.read_bytes());closed={k:inspect(p)for k,p in [('controller',B/'readbacks'/(j+'-controller')/'process/contained'),*[(x,O/x/'process/contained')for x in ['preflight','factor-preflight','train']]]};assert all(x['all_processes_closed']for x in closed.values());t=load(O/'terminal.json');s=load(N/'train_stopped_summary.json');r=dict(terminal=t,closures=closed,summary=dict(model_revision=s['actual_model_revision'],model_epoch=s['model_epoch'],parameters=s['parameters'],reason=s['reason'],counters=s['historical_summary']['composite_counters'],search=s['historical_summary']['runtime_plan']['search']),files={k:file_record(p)for k,p in dict(summary=N/'train_stopped_summary.json',package=N/'train_stopped_state.json',execution=N/'execution.json',job=O/'job.json',original_job=C/'original-job.json',initial=C/'initial-state.json',runtime=C/'runtime.json').items()},UTC=datetime.datetime.now(datetime.timezone.utc).isoformat());r['next']=launch(B/'requests/stockgen-ns-classic-roundrobin1-m40-20261130/request.json');print(json.dumps(r))
'''
s12=r'''from pathlib import Path
import json,sys,datetime
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/fleet-workspace-466-20261130'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
j='stockgen-ns-classic-geometry2-jump12-20261130';O=B/'readbacks'/j;C=B/'requests'/j;N=O/'train/native';load=lambda p:json.loads(p.read_bytes());closed={k:inspect(p)for k,p in [('controller',B/'readbacks'/(j+'-controller')/'process/contained'),*[(x,O/x/'process/contained')for x in ['preflight','factor-preflight','train']]]};assert all(x['all_processes_closed']for x in closed.values());s=load(N/'train_stopped_summary.json');r=dict(terminal=load(O/'terminal.json'),closures=closed,summary=dict(model_revision=s['actual_model_revision'],model_epoch=s['model_epoch'],parameters=s['parameters'],reason=s['reason'],counters=s['historical_summary']['composite_counters'],search=s['historical_summary']['runtime_plan']['search']),files={k:file_record(p)for k,p in dict(summary=N/'train_stopped_summary.json',package=N/'train_stopped_state.json',execution=N/'execution.json',job=O/'job.json',original_job=C/'original-job.json',initial=C/'initial-state.json',runtime=C/'runtime.json').items()},UTC=datetime.datetime.now(datetime.timezone.utc).isoformat());print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'M40-geometry2-closed-and-RR-next','17',s):'M40',e.submit(remote,'Jump12-geometry2-closed','12',s12):'Jump12'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();print(k,json.dumps(v['summary']));print('next',v.get('next'))
