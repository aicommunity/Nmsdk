from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)];from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime
B=Path('D:/Projects/TimeLearnerWorker');J='branch-ns-cpair-recognition-win8-20261201-r2';O=B/'jobs'/J;sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['execution']=='completed';cases={}
for role in ['asymrm_c1nf','tau_h0_cquarter']:
 phases={}
 for phase in ['confirmation','Test']:
  P=O/(role+'-'+phase);t=json.loads((P/'terminal.json').read_bytes());audit=json.loads((P/'full-primary-audit.json').read_bytes());spec,observations=load_physical_model_data_evaluation(P/'native/evaluation.json');assert len(observations)==8 and audit['frozen_model_verified'];timing=summarize_trial_timing(spec,observations,audit['metrics'])
  phases[phase]=dict(terminal=file_record(P/'terminal.json'),counts=t['counts'],timing=timing,model_revision=t['model_revision'],threshold=t['effective_threshold'],source_training_outcome=t['source_training_outcome'],frozen_model_verified=True,source_job=file_record(P/'native/job.json'))
 cases[role]=phases
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),terminal=file_record(O/'terminal.json'),cases=cases,source_training_outcomes_unchanged=True,independent_positive_holdout=False,new_Train=False,primary_archive_and_figures_pending=True,scientific_verdict=None)))
'''
v=remote('Win8-BranchNs-closed-recognition-timing-20261201','8',s,py='C:/Python313/python.exe -X utf8',timeout=60)
for name,cases in v['cases'].items():
 c=cases['Test'];target=next(x for x in c['timing']['trials']if x['label']=='target');print(name,{k:c['counts'][k]for k in ['TP','FP','FN','TN']},dict(before_last=target['before_last_input_count'],spike_delays_ms=[1000*t for t in target['spike_times_from_last_input']]))
