from pathlib import Path
import datetime,importlib.util,json,os,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run as convert
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=load(c/'request.json');prior=b/'controls'/request['predecessor_proposal_controls'];start=time.monotonic();write(c/'waiting.json',dict(proposal=str(prior),maximum_wait_seconds=3600,native_job_started=False))
 while True:
  assert not any((prior/n).exists()for n in ('exception.json','supervisor-exception.json')),'source_proposal_failed'
  owner=prior/'supervisor-owner.json';closed=owner.exists()and not live(api,k,load(owner));owners=list(prior.rglob('owned-process.json'));closed=closed and owners and all(not live(api,k,load(p))for p in owners)
  if(prior/'terminal.json').exists()and closed:break
  assert time.monotonic()-start<3600,'source_proposal_not_closed_within_wait'
  time.sleep(5)
 result=load(prior/'terminal.json');assert result['tests']['successful']and result['tests']['testsRun']==9
 proposal=load(prior/'proposal.json');assert proposal['rule']==request['rule']and proposal['source_model_revision']==request['source_model_revision']and proposal['all_baseline_primary_bytes_verified']and not proposal['calibrated']and not proposal['classification_assessed']
 assert all(v['root_commit']==request['proposal_code_root']for v in load(prior/'request.json')['sources'].values())
 write(c/'bound-proposal.json',dict(source=file_record(prior/'proposal.json'),proposal=proposal))
 if proposal['status']!='candidate':
  write(c/'terminal.json',dict(kind='Classic_policy4_threshold_confirmation_not_run',reason=proposal['reason'],proposal_status=proposal['status'],native_execution_started=False,source_training_outcome='budget_exhausted',scientific_verdict=None));sys.exit(0)
 source=b/'jobs/classic-policy4-data2-identity-dj10/native/model.json';record=file_record(source);data=load(source);assert data['sha256']=='6bd6ed4f90ccad569ff7eb4c40583df8257c4847017716f9943361a746cb7471'and data['sha256']==proposal['source_model_data_sha256']and data['model_revision']==request['source_model_revision'];audit_physical_model_data(data,frozen=True)
 common=dict(schema_version=1,runtime_manifest=file_record(b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json'),sdk_source=str(s),python_source=str(s));name='classic-policy4-data3-midgap-dk10'
 plan=dict(common,kind='timelearner_prepared_physical_threshold_plan',source_data=record,controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,threshold=proposal['threshold']);write(c/'threshold-plan.json',plan);prepare_threshold(c/'threshold-plan.json');convert(plan['controls'])
 path=Path(plan['output'])/'native/model.json';model=load(path);physical=audit_physical_model_data(model,frozen=True);assert physical['effective_threshold']==proposal['threshold'];native=load(Path(plan['output'])/'terminal.json');assert native['native_process_completed']and native['physical_roundtrip_verified']
 code=c/'prepared_physical_evaluation.py';assert file_record(code)['sha256']=='f0a5a43f38cd775ac52e372564089fe7900e234bd7fd39e36ead19c3c203f031';name='Scripts.StructTrain.TimeLearner.prepared_physical_evaluation';spec=importlib.util.spec_from_file_location(name,code);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 job=dict(request['job'],implementation_id=model['implementation_id']);evaluation=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=job['run_id'],source_data=file_record(path),runtime_manifest=common['runtime_manifest'],sdk_source=str(s),worker_origin=dict(root_commit='0c8766b52f011c25d2ab64aa78277163ce081387',path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(code)['sha256']),job=job);write(c/'evaluation-plan.json',evaluation);controls=module.prepare(c/'evaluation-plan.json');write(c/'prepared-candidate.json',dict(controls=str(controls),model_revision=model['model_revision'],threshold=proposal['threshold'],source_training_outcome='budget_exhausted'));module.run(controls)
 actual=load(b/'jobs'/job['run_id']/'terminal.json');assert actual['execution']=='completed'and actual['validity']=='valid'and actual['complete_observations']==8 and actual['threshold']==proposal['threshold'];assert file_record(source)==record
 write(c/'terminal.json',dict(kind='timelearner_Classic_policy4_actual_same_matrix_threshold_result',schema_version=1,actual_evaluation=actual,source_model_revision=data['model_revision'],threshold_proposal=file_record(prior/'proposal.json'),source_training_outcome='budget_exhausted',source_unchanged=True,training_certificate_transferred=False,calibration_confirmed=False,independent_evaluation=False,new_Train=False,scientific_verdict=None))
except SystemExit:raise
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
