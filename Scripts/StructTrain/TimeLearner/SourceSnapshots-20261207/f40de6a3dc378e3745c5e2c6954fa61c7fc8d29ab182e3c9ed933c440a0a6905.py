from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-measured-count-native-win-a3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
native=b/'jobs/windows-branch-measured-count-M4-a3/train/native';p=native/'train_stopped_summary.json';record=file_record(p);execution=json.loads((native/'execution.json').read_bytes());assert next(r for r in execution['artifacts']if r['path']==p.name)==dict(path=p.name,bytes=record['size'],sha256=record['sha256'])
s=json.loads(p.read_bytes());assert s['sha256']==sha({k:v for k,v in s.items()if k!='sha256'});h=s['historical_summary'];out=dict(source_summary=record,historical_keys=list(h),historical_revision=h['actual_model_revision'],actual_revision=s['actual_model_revision'],historical_verification_fields={k:v for k,v in h.items()if any(x in k for x in ('final','verif','certif'))},terminal_selection_event={k:v for k,v in s['terminal_event'].items()if k in ('status','fresh_all_input_verification','historical_measurements_rebound_to_actual_epoch','actual_model_epoch','search_terminal_epoch','actual_model_revision','search_terminal_revision','native_transactions')})
proof_path=b/'jobs/windows-closed-measured-count-primary-audit-i1/tmp/matched-count-training-audit.json';proof=json.loads(proof_path.read_bytes());out['prior_audit_record']=file_record(proof_path);out['prior_audit_keys']=list(proof['full_primary_audit'])
print(json.dumps(out,allow_nan=False))
