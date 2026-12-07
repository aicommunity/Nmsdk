from tl_remote_api_20261130 import *
import concurrent.futures
base=r'''from pathlib import Path
import json,sys,datetime
B=Path(BASE);A=B/ACTOR;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.runtime import file_record
r={}
for name,native_directories in CASES.items():
 r[name]={}
 for phase,path in native_directories.items():
  N=Path(path);job=json.loads((N/'job.json').read_bytes());files=[N/'job.json',N/'execution.json',N/'evaluation.json',*sorted(N.glob('trial-*.json'))];before=[file_record(p)for p in files];audit=audit_execution('physical-model-evaluate',N,job,(job['source_model_data'],));spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,observations,audit['metrics']);assert before==[file_record(p)for p in files];r[name][phase]=dict(counts=audit['metrics']['pooled_counts'],frozen_model_verified=audit['frozen_model_verified'],target_timing=[t for t in timing['trials']if t['label']=='target'],all_trial_timing=timing,files_unchanged=True,files=before,data_only_audit=True,original_Native_process_not_reattested=True)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=r,new_native_model_calls=0)))
'''
specs=[]
for ip,b,actor,py,names in [('8','D:/Projects/TimeLearnerWorker','source-large-observation-calibration-20261130','C:/Python313/python.exe',['branch-nsgen-geometry2-win8-actual-test-20261130','classic-nsgen-roundrobin1-win8-actual-test-20261130']),('14','C:/Projects/TimeLearnerWorker','source-generated-catalogue-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',['branch-nsgen-cap32-win14-actual-test-20261130'])]:
 cases={j:{p:b+'/jobs/'+j+'-'+p+'/native'for p in ['confirmation','frozen-test']}for j in names};specs.append((ip,py,base.replace('BASE',repr(b)).replace('ACTOR',repr(actor)).replace('CASES',repr(cases))))
b='/home/user/Nmsdk-experiments';cases={j:{p:b+'/readbacks/jump12-gen-ns-pair-test-20261130-primary/'+j+'-'+p+'/native'for p in ['confirmation','frozen-test']}for j in ['stockgen-ns-classic-baseline-jump12-20261130','stockgen-ns-classic-geometry2-jump12-20261130']};specs.append(('12','python3',base.replace('BASE',repr(b)).replace('ACTOR',repr('operators/fleet-workspace-466-20261130')).replace('CASES',repr(cases))))
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'new-variants-actual-audit-timing-'+ip,ip,s,py=py):ip for ip,py,s in specs}
 for f in concurrent.futures.as_completed(fs):
  r=f.result();print(fs[f],[(name,[(p,x['counts'],[t['spike_times_from_last_input']for t in x['target_timing']])for p,x in phases.items()])for name,phases in r['cases'].items()])
