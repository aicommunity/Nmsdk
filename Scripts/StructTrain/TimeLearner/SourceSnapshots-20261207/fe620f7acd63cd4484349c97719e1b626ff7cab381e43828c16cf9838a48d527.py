from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-long-model-baseline-a2';out={'exists':r.exists()}
for n in ('terminal.json','exception.json','controller-result.json','evaluation/exception.json','evaluation/terminal.json','evaluation/source-audit.json','evaluation/evaluation-started.json','evaluation/process-result.json','evaluation/audit.json'):
 p=r/n
 if p.exists():
  v=json.loads(p.read_bytes());out[n]={k:v[k] for k in ('reason','traceback','execution','all_processes_closed','diagnostic_evaluation_checked','native_execution_and_observations_checked','package_digest_verified','model_revision','model_epoch','training_outcome','terminal_events','trials','metrics') if k in v}
out['native_trial_packets']=len(list((r/'evaluation/native').glob('*trial*.json')));out['native_execution_exists']=(r/'evaluation/native/execution.json').exists();print(json.dumps(out))
