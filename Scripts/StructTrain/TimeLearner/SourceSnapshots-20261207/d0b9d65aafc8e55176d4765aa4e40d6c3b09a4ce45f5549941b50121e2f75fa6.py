from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
s='''from pathlib import Path
import sys,json,datetime
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/publication-LT-67050207245b-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize
from Scripts.StructTrain.TimeLearner.linux_frozen_physical_followups import CADENCE_PHASES
O=B/'readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201';rows=[];results=[]
for p in sorted(O.glob('*-result.json')):
 record=json.loads(p.read_bytes());M=Path(record['native_manifest']['path']);assert file_record(M)==record['native_manifest'];m=json.loads(M.read_bytes());assert m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'];N=M.parent/'native';spec=json.loads((N/'evaluation.json').read_bytes());observations=[json.loads((N/t['observation']).read_bytes())for t in spec['trials']];timing=summarize_trial_timing(spec,observations,m['analysis']['metrics']);target=next(x for x in timing['trials']if x['label']=='target');rows.append(dict(phase=record['phase'],result_file=file_record(p),manifest=file_record(M),model_revision=record['model_revision'],threshold=record['threshold'],counts=record['counts'],target_timing=target,all_trial_timing=timing['trials'],source_process_closure_recorded_by_producer=True,source_execution_not_reattested=True));results.append((record['phase'],record))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=O.name,completed_case_summary=summarize(results,CADENCE_PHASES),cases=rows,all32_complete=len(rows)==32,new_Native_calls=0,new_training=False,new_threshold_selection=False,scientific_verdict=None)))
'''
v=remote('Worker4-Ns-cadence-first-timing-20261201','4',s,timeout=60)
dest=R/'Docs/StructTrain/TimeLearner/NsCadencePartialTiming-20261201.json'
print(json.dumps(write_json_record(dest,dict(kind='timelearner_partial_Ns_cadence_actual_timing',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='Worker4',result=v,
 full_mode_matrix_accepted=False,whole32_accepted=False,scientific_verdict=None),output_root=dest.parent)['file']))
for c in v['cases']:print(json.dumps(dict(phase=c['phase'],counts={k:c['counts'][k]for k in ['TP','FP','FN','TN']},target_before_last=c['target_timing']['before_last_input_count'],spike_delays_ms=[1000*x for x in c['target_timing']['spike_times_from_last_input']])) )
