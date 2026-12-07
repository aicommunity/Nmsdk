from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)];from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
s=r'''from pathlib import Path
import sys,json,datetime
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-tau-cquarter-cadence32-jump12-20261201';O=B/'readbacks'/J;sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['completed_cases']==32
rows=[]
for p in sorted(O.glob('*-result.json')):
 record=json.loads(p.read_bytes());M=Path(record['native_manifest']['path']);assert file_record(M)==record['native_manifest'];m=json.loads(M.read_bytes());assert m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'];N=M.parent/'native';spec=json.loads((N/'evaluation.json').read_bytes());observations=[json.loads((N/t['observation']).read_bytes())for t in spec['trials']];timing=summarize_trial_timing(spec,observations,m['analysis']['metrics']);target=next(x for x in timing['trials']if x['label']=='target');assert len(observations)==8
 rows.append(dict(phase=record['phase'],result_file=file_record(p),native_manifest=file_record(M),model_revision=record['model_revision'],threshold=record['threshold'],counts={k:record['counts'][k]for k in ['TP','FP','FN','TN']},target_position=target['presentation_index']+1,before_last_input_count=target['before_last_input_count'],spike_times_from_last_input=target['spike_times_from_last_input'],all_observations=8))
assert len(rows)==32
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),terminal=file_record(O/'terminal.json'),completed_cases=32,observations=256,cases=rows,new_training=False,new_threshold_selection=False,original_training_outcome=terminal['original_training_outcome'],all_permutations_checked=False,full_primary_archive_and_independent_reader_and_figures_pending=True,source_manifest_consistency_checked=True,native_execution_not_reattested_by_this_metadata_reader=True,scientific_verdict=None)))
'''
v=remote('Jump12-BranchRs-cadence32-complete-summary-20261201','12',s,timeout=60)
dest=R/'Docs/StructTrain/TimeLearner/BranchRsCadence32Complete-20261201.json';print(json.dumps(write_json_record(dest,dict(kind='timelearner_BranchRs_complete32_cadence_timing',schema_version=1,result=v,full_mode_matrix_complete=False,scientific_verdict=None),output_root=dest.parent)['file']))
print(json.dumps(dict(cases=v['completed_cases'],observations=v['observations'],window_counts={str(x['counts'])for x in v['cases']},premature_target_cases=[dict(phase=x['phase'],target_position=x['target_position'],before_last=x['before_last_input_count'],spike_delays_ms=[1000*t for t in x['spike_times_from_last_input']])for x in v['cases']if x['before_last_input_count']]),default=list))
