from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
s='''from pathlib import Path
import sys,json,hashlib,datetime
B=Path(BASE);sys.path.insert(0,str(B/'operators'/ACTOR))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize
from Scripts.StructTrain.TimeLearner.linux_frozen_physical_followups import CADENCE_PHASES
O=B/'readbacks'/JOB;rows=[];results=[]
for p in sorted(O.glob('*-result.json')):
 record=json.loads(p.read_bytes());M=Path(record['native_manifest']['path']);assert file_record(M)==record['native_manifest'];m=json.loads(M.read_bytes());assert m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'];N=M.parent/'native';spec=json.loads((N/'evaluation.json').read_bytes());observations=[json.loads((N/t['observation']).read_bytes())for t in spec['trials']];timing=summarize_trial_timing(spec,observations,m['analysis']['metrics']);target=next(x for x in timing['trials']if x['label']=='target');rows.append(dict(phase=record['phase'],result_file=file_record(p),manifest=file_record(M),model_revision=record['model_revision'],threshold=record['threshold'],counts=record['counts'],target_timing=target,all_trial_timing=timing['trials'],source_process_closure_recorded_by_producer=True,source_execution_not_reattested=True));results.append((record['phase'],record))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=JOB,completed_case_summary=summarize(results,CADENCE_PHASES),cases=rows,all32_complete=len(rows)==32,new_Native_calls=0,new_training=False,new_threshold_selection=False,scientific_verdict=None)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor','frozen-cadence-ce8ec986e414-20261201','classic-rs-tau-cquarter-cadence32-m40-20261201'),('Jump12','12','/home/user/Nmsdk-experiments','frozen-cadence-91d2b4f25720-20261201','branch-rs-tau-cquarter-cadence32-jump12-20261201')];out=[]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={pool.submit(remote,n+'-cadence-timing-20261201',ip,s.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('JOB',repr(j)),timeout=90):n for n,ip,b,a,j in tasks}
 for f in concurrent.futures.as_completed(fs):
  n=fs[f]
  try:
   v=f.result();out.append(dict(worker=n,result=v));print(json.dumps(dict(worker=n,complete_cases=len(v['cases']),targets=[dict(phase=x['phase'],counts={k:x['counts'][k]for k in ['TP','FP','FN','TN']},target_position=x['target_timing']['presentation_index']+1,before_last=x['target_timing']['before_last_input_count'],spike_delays_ms=[1000*t for t in x['target_timing']['spike_times_from_last_input']])for x in v['cases']])))
  except Exception as e:out.append(dict(worker=n,error=repr(e)));print(json.dumps(dict(worker=n,error=repr(e))))
dest=R/'Docs/StructTrain/TimeLearner/RsCadencePartialTiming-20261201-snapshot4.json';print(json.dumps(write_json_record(dest,dict(kind='timelearner_partial_Rs_cadence_actual_timing',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=out,full_mode_matrix_accepted=False,whole32_per_model_accepted=False,scientific_verdict=None),output_root=dest.parent)['file']))
