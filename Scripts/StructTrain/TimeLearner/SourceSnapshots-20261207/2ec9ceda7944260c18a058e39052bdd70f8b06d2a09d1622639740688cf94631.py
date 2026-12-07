from pathlib import Path
import importlib.util,json,sys,unittest,traceback,datetime
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 request=json.loads((c/'request.json').read_bytes());prior=b/'controls/classic-policy4-primary-audit-dj4';proof=json.loads((prior/'terminal.json').read_bytes());assert proof['analysis']['full_primary_training_audit']and proof['all_processes_closed']and not live(api,k,json.loads((prior/'process/owned-process.json').read_bytes()))
 for leaf,origin in request['sources'].items():assert file_record(c/leaf)['sha256']==origin['sha256']
 names=[('training_search_report.py','Scripts.StructTrain.TimeLearner.training_search_report'),('terminal_search_report.py','Scripts.StructTrain.TimeLearner.terminal_search_report'),('test_terminal_search_report.py','Scripts.StructTrain.TimeLearner.tests.test_terminal_search_report')]
 for leaf,name in names:
  spec=importlib.util.spec_from_file_location(name,c/leaf);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(sys.modules[names[-1][1]].TerminalSearchReportTest)
 with(c/'tests.log').open('x',encoding='utf-8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 checks=dict(testsRun=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful());write(c/'unit-checks.json',checks);assert r.testsRun==10 and r.wasSuccessful()and not r.skipped
 native=prior/'restored/science/train/native';summary_path=native/'train_stopped_summary.json';before=file_record(summary_path);bound=json.loads((prior/'input/bundle.json').read_bytes())['members']['science/train/native/train_stopped_summary.json'];assert before['sha256']==bound['sha256']and before['size']==bound['bytes'];summary=json.loads(summary_path.read_bytes());job=json.loads((native/'job.json').read_bytes());audited=file_record(prior/'primary-audit.json');report=sys.modules[names[1][1]].project_terminal_search_summary(summary,job['configuration']['model']);write(c/'summary-projection.json',report)
 assert report['actual_parameters']==proof['analysis']['selected_parameters']and report['actual_parameters'][1]['length']==200 and report['historical_search']['actual_parameters'][1]['length']==202
 assert report['actual_model_epoch']==34 and report['transcript_model_epoch']==33 and not report['matching_candidate_trial_ids_at_actual_epoch']and not report['producer_reported_fresh_all_input_verification'];assert file_record(summary_path)==before
 rows=[dict(input_index=x['input_index'],length=x['parameters']['length'],synapses=x['parameters']['synapses'],amplitude_residual=x['amplitude_residual'],timing_low=x['timing_low'],timing_high=x['timing_high'],within_timing=x['within_timing'],within_amplitude=x['within_amplitude'],model_epoch=x['model_epoch'],model_revision=x['model_revision'],trial_id=x['trial_id'])for x in report['historical_search']['recorded_candidate_measurements']]
 write(c/'analysis-readback.json',dict(kind='audited_terminal_search_history_readback',schema_version=1,source_summary=before,completed_primary_audit=audited,sources=request['sources'],unit_checks=checks,actual_parameters=report['actual_parameters'],search_terminal_parameters=report['historical_search']['actual_parameters'],actual_model_revision=report['actual_model_revision'],actual_model_epoch=report['actual_model_epoch'],transcript_epoch=report['transcript_model_epoch'],historical_matching_physics=report['historical_candidates_matching_actual_physics'],actual_epoch_matching_trials=report['matching_candidate_trial_ids_at_actual_epoch'],final_groups=report['historical_final_verification_group_ids'],probe_count=report['historical_search']['producer_reported_search_probes'],edits=report['historical_search']['producer_reported_edits'],rows=rows,training_outcome=report['outcome'],reason=report['reason'],fresh_final_verification=report['producer_reported_fresh_all_input_verification'],full_primary_audit_confirmed_by_separate_process=True,training_certificate_verified=False,scientific_verdict=None))
 write(c/'terminal.json',dict(tests=checks,real_summary9_formatted=True,source_summary=before,actual_model_revision=report['actual_model_revision'],restored_length=200,last_search_length=202,measurement_epochs_not_rebound=True,readback=file_record(c/'analysis-readback.json'),scientific_verdict=None))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
