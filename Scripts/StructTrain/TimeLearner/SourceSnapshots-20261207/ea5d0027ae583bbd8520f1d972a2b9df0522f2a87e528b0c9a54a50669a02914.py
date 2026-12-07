from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-frozen-study-win-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
name='windows-measured-count-frozen-new-foils-s1';c=b/'controls'/name;o=b/'jobs'/name;terminal=json.loads((o/'terminal.json').read_bytes());audit=json.loads((o/'audit.json').read_bytes());process=json.loads((o/'process-result.json').read_bytes());assert terminal['execution']=='completed'and terminal['validity']=='valid'and audit['frozen_model_verified']and process['all_processes_closed']
metrics=audit['metrics'];spec=json.loads((c/'specification.json').read_bytes());job=json.loads((Path(spec['inputs'])/'job.json').read_bytes());byid={t['trial_id']:t for t in job['trials']};rows=[]
for t in metrics['trials']:
 r=dict(t,pattern_isi=byid[t['trial_id']]['pattern_isi'])
 if t['classification']in ('TP','FP','FN'):
  obs=json.loads((o/'native'/('trial-'+str(t['presentation_index'])+'.json')).read_bytes());r.update(actual_stimulus_times=obs['stimulus_times'],actual_spike_times=obs['spike_times'])
 rows.append(r)
print(json.dumps(dict(kind='timelearner_measured_count_complete_new_foil_result',schema_version=1,terminal=terminal,process=process,trial_count=len(rows),trials=rows,source_audit=file_record(o/'audit.json'),source_execution=file_record(o/'native/execution.json'),source_specification=file_record(c/'specification.json'),source_original_data_control=spec['source_controls'],scientific_verdict=None),allow_nan=False))
