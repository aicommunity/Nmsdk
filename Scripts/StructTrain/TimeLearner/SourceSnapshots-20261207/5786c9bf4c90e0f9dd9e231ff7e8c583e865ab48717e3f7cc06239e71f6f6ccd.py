from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-measured-count-M4-a3/train/native');sys.path.insert(0,'C:/Projects/TimeLearnerWorker/source-measured-count-native-win-a3');sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
s=json.loads((b/'train_stopped_summary.json').read_bytes());h=s['historical_summary'];rows=[]
for n in range(155,159):
 p=b/'composite-measurements'/('group-'+str(n).zfill(6)+'.json');v=json.loads(p.read_bytes());assert v['group_id']in h['final_group_ids']and v['complete_group']and v['consumed']and v['group_state']=='completed'and v['rejection_reason']==''
 rows.append(dict(source=file_record(p),group_id=v['group_id'],logical_request=v['logical_request'],measurement=v['measurement'],selection_status=v['selection']['status'],complete_group=v['complete_group'],consumed=v['consumed']))
refs=h['references'];out=dict(historical_references=refs,final_observations=rows,historical_model_revision=h['actual_model_revision'],historical_model_epoch=h['model_epoch'],tolerances=h['tolerances'],certificate=h['certificate'],terminal_event_fresh_flag=s['terminal_event']['fresh_all_input_verification'])
assert len(json.dumps(out))<65536
print(json.dumps(out,allow_nan=False))
