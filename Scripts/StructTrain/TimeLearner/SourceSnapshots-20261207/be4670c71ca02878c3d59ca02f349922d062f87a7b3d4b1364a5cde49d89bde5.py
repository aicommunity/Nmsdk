from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import datetime,json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
rows=[]
for profile in ['gen','psi25','psi10']:
 for topology in ['classic','branch']:
  name='stock'+profile+'-ns-'+topology+'-m40-20261130';O=B/'readbacks'/name;closures={k:inspect(p)for k,p in [('controller',B/'readbacks'/(name+'-controller')/'process/contained'),('preflight',O/'preflight/process/contained'),('factor-preflight',O/'factor-preflight/process/contained'),('train',O/'train/process/contained')]};assert all(v['all_processes_closed']for v in closures.values());e=json.loads((O/'train/native/execution.json').read_bytes());s=json.loads((O/'train/native/train_stopped_summary.json').read_bytes());rows.append(dict(source_job=name,source_Train_outcome=e['training_outcome'],model_revision=e['model_revision'],model_epoch=s['actual_model_epoch'],closed_native_groups=closures,source_files={k:file_record(p)for k,p in [('execution',O/'train/native/execution.json'),('summary',O/'train/native/train_stopped_summary.json'),('package',O/'train/native/train_stopped_state.json'),('original_control',B/'requests'/name/'request.json'),('runtime',B/'requests'/name/'runtime.json')]}))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=rows,source_only_no_new_native_calls=True)))
'''
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Matched-Ns-six-rejected-candidates-analysis4-20261130-r2');r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()};r['result']=json.loads((O/'result.json').read_bytes())if(O/'result.json').is_file()else None;print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'M40-six-Ns-primary-origin-proof','17',s17,timeout=55):'M40',e.submit(remote,'Worker4-six-Ns-rejected-result','4',s4):'4'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();print(k,'cases',len(v.get('cases',[]))if k=='M40'else[(x['source_job'],x['reason'],x['per_input'])for x in v.get('result',{}).get('cases',[])])
