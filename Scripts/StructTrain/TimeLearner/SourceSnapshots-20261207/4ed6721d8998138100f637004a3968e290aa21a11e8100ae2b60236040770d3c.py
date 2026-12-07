from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-predecessor-win-e1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
helper_path=b/'source-measured-count-native-win-a2/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py';s=importlib.util.spec_from_file_location('predecessor_closed_case_kernel',helper_path);helper=importlib.util.module_from_spec(s);s.loader.exec_module(helper)
c=b/'controls/windows-measured-count-predecessor-matrix-e1';o=b/'jobs'/c.name;matrix=json.loads((c/'matrix-manifest.json').read_bytes());rows=[]
for case in matrix['cases']:
 closed=o/'workers'/case['id']/'closed-case.json'
 if not closed.exists():continue
 stored=json.loads(closed.read_bytes());leaf=Path(case['output']);terminal=json.loads((leaf/'terminal.json').read_bytes());assert file_record(leaf/'terminal.json')==stored['source_terminal']and terminal==stored['terminal']and terminal['model_revision']==matrix['model_revision']and terminal['threshold']==matrix['threshold']and terminal['complete_native_observations']and terminal['cadence_evidence']['complete_contiguous_observations_verified']and terminal['frozen_model_verified']
 process=json.loads((leaf/'process-result.json').read_bytes());assert process['execution']=='completed'and process['all_processes_closed'];kernel=helper.verify_original_kernel(json.loads((leaf/'process/owned-process.json').read_bytes()))
 observations=[]
 for i in range(2):
  p=leaf/'native'/('trial-'+str(i)+'.json');v=json.loads(p.read_bytes());assert v['complete']and v['valid']and not v['censored']and v['model_before']==v['model_after']==matrix['model_revision']
  observations.append(dict(trial_id=v['trial_id'],sample_id=v['sample_id'],stimulus_times=v['stimulus_times'],spike_times=v['spike_times'],spike_count=v['spike_count'],events_before_last_input=[x for x in v['spike_times']if x<v['stimulus_times'][-1]-1e-12],source_observation=file_record(p)))
 rows.append(dict(id=case['id'],study=case['study'],condition_fingerprint=case['condition_fingerprint'],counts=terminal['counts'],events=observations,source_terminal=file_record(leaf/'terminal.json'),kernel=kernel))
terminal=json.loads((c/'orchestration-terminal.json').read_bytes());comparisons=json.loads((o/'protocol-comparisons.json').read_bytes());assert terminal['cases']==14 and terminal['trials']==28 and len(rows)==14
print(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),declared_conditions=14,closed_conditions=len(rows),declared_trials=28,model_revision=matrix['model_revision'],threshold=matrix['threshold'],closed_cases=rows,full_matrix_complete=True,matrix_terminal=terminal,protocol_comparisons=comparisons,source_matrix_terminal=file_record(c/'orchestration-terminal.json'),source_protocol_comparisons=file_record(o/'protocol-comparisons.json'),scientific_verdict=None)))
