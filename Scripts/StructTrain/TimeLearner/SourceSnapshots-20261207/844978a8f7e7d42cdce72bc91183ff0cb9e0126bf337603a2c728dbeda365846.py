from pathlib import Path
import json,sys,math,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');a=b/'source-measured-count-native-win-a3';sys.path.insert(0,str(a));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
 def read(p):return json.loads(p.read_bytes())
 old_path=b/'jobs/windows-count-search-profile-a1/recorded-search-profile.json';new_path=b/'jobs/windows-measured-count-search-profile-l1/recorded-search-profile.json'
 old=read(old_path);new=read(new_path)
 jobs=[]
 for profile in(old,new):
  assert file_record(Path(profile['source_summary']['path']))==profile['source_summary']
  assert file_record(Path(profile['source_prior_full_audit']['path']))==profile['source_prior_full_audit']
  p=Path(profile['source_consumed_job']['path']);assert file_record(p)==profile['source_consumed_job'];job=read(p);c=dict(job['configuration']);c.pop('run_id');jobs.append(c)
 assert jobs[0]==jobs[1],'matched_configuration_differs_beyond_run_id'
 assert old['tolerances']==new['tolerances']and old['recorded_candidates']==new['recorded_candidates']==75
 rows=[]
 for index in range(3):
  before=[r for r in old['candidate_rows']if r['input_index']==index and r['within_timing']]
  after=[r for r in new['candidate_rows']if r['input_index']==index and r['within_timing']]
  assert before and after and all(math.isfinite(r['amplitude_residual'])for r in before+after)
  best_old=min(before,key=lambda r:abs(r['amplitude_residual']));best_new=min(after,key=lambda r:abs(r['amplitude_residual']))
  rows.append(dict(input_index=index,old_terminal=old['actual_terminal_parameters'][index],new_terminal=new['actual_terminal_parameters'][index],old_timing_ready_candidates=len(before),new_timing_ready_candidates=len(after),old_best_amplitude_residual=best_old['amplitude_residual'],new_best_amplitude_residual=best_new['amplitude_residual'],old_best_candidate=best_old,new_best_candidate=best_new,new_residual_within_original_amplitude_tolerance=best_new['within_amplitude'],timing_ready_parameter_sequences=dict(old=[r['parameters']for r in before],new=[r['parameters']for r in after])))
 result=dict(kind='timelearner_matched_count_recorded_search_comparison',schema_version=1,old_profile=file_record(old_path),new_profile=file_record(new_path),configuration_equal_except_run_id=True,tolerances=old['tolerances'],common_cold_configuration_sha256=sha(jobs[0]),old_model_revision=old['actual_terminal_model_revision'],new_model_revision=new['actual_terminal_model_revision'],old_outcome=old['outcome'],new_outcome=new['outcome'],old_reason=old['reason'],new_reason=new['reason'],candidates_per_attempt=75,rows=rows,old_jointly_ready=sum(r['jointly_ready']for r in old['by_input']),new_jointly_ready=sum(r['jointly_ready']for r in new['by_input']),classification_compared=False,search_decisions_independently_replayed=False,global_optimum_proven=False,independent_stochastic_repetitions=False,scientific_verdict=None)
 out=b/'jobs/windows-measured-count-search-comparison-l1';assert not out.exists();out.mkdir();(out/'comparison.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
