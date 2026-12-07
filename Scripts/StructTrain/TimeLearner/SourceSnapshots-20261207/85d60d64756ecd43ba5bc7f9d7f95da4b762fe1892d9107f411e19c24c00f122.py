from pathlib import Path
import os,sys,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
T=Path(os.environ['TEMP']);envelope=json.loads((T/'tl-cycle-M40-Rs-training-stop-scope-20261201-20261130.json').read_bytes());assert envelope['rc']==0
v=json.loads(envelope['stdout']);assert v['new_Native_calls']==0 and not v['current_read_is_full_audit']
a,b=v['rows'];assert a['actual']['outcome']=='invalid_observation'and a['actual']['reason']=='rejected_candidate_window:ambiguous'
assert b['actual']['outcome']=='budget_exhausted'and b['actual']['reason']=='maximum_sweeps_exhausted'
assert len(b['historical']['final_group_ids'])==4 and b['plan']['search']['maximum_sweeps']==1
restore=[c for c in b['candidates']if c['measurement_purpose']=='selected_state_restore']
assert [c['input_index']for c in restore]==[0,1,2]
assert all(c['within_timing'] and not c['within_amplitude'] and abs(c['amplitude_residual'])>1e-5 for c in restore)
record=dict(kind='timelearner_recorded_Classic_Rs_training_stop_scope',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_read=v,
 selected_local_restores=restore,local_measurements_are_terminal_certificate=False,
 historical_final_and_actual_restored_revisions_differ=True,
 terminal_fresh_residuals_recomputed_in_this_read=False,
 whole_Train_reaudited_in_this_read=False,native_execution_reattested=False,
 counterfactual_larger_search_not_yet_performed=True,scientific_verdict=None)
D=R/'Docs/StructTrain/TimeLearner';print(json.dumps(write_json_record(D/'ClassicRsSearchLimits-20261201.json',record,output_root=D)['file']))
E=D/'AlgorithmDescriptions/revision7/edition-inputs.json';ed=json.loads(E.read_bytes())
case=next(x for x in ed['new_cases']if x['id']=='classic-rs-cquarter-20261201')
case.update(specific_training_limit_for_narrative_verified=True,training_stop_reason='maximum_sweeps_exhausted',
 training_stop_source='../../ClassicRsSearchLimits-20261201.json',maximum_candidates_per_input=8,
 maximum_sweeps=1,selected_local_amplitude_residuals_meet_tolerance=False,
 local_residuals_are_final_certificate=False)
if '../../ClassicRsSearchLimits-20261201.json'not in ed['evidence']:ed['evidence'].append('../../ClassicRsSearchLimits-20261201.json')
E.write_text(json.dumps(ed,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
