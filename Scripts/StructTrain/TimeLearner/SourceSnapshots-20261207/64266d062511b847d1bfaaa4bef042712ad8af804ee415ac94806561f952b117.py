from pathlib import Path
import datetime,importlib.util,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run as convert
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=json.loads((c/'request.json').read_bytes());prior=b/'controls/classic-policy4-primary-audit-dj4';proof=json.loads((prior/'terminal.json').read_bytes());assert proof['analysis']['full_primary_training_audit']and proof['all_processes_closed']
 assert not live(api,k,json.loads((prior/'supervisor-owner.json').read_bytes()))and not live(api,k,json.loads((prior/'process/owned-process.json').read_bytes()))
 source=prior/'model-data.json';record=file_record(source);assert record['sha256']==request['source_DATA1_file_sha256'];data=json.loads(source.read_bytes());assert data['model_revision']==request['source_model_revision']and data['sha256']==request['source_DATA1_document_sha256']
 assert source_closure(s)['root']['head']=='891a75b39b2b020025aedc7e6158f89fd2f25ed2';audit_physical_model_data(data)
 common=dict(schema_version=1,runtime_manifest=file_record(b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json'),sdk_source=str(s),python_source=str(s))
 name='classic-policy4-data2-identity-dj10';plan=dict(common,kind='timelearner_prepared_physical_conversion_plan',source_data=record,controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,conversion_spec=request['conversion_spec'],reference_amplitudes=[]);write(c/'conversion-plan.json',plan);prepare_conversion(c/'conversion-plan.json');convert(plan['controls'])
 output=Path(plan['output']);terminal=json.loads((output/'terminal.json').read_bytes());assert terminal['native_process_completed']and terminal['physical_roundtrip_verified'];path=output/'native/model.json';model=json.loads(path.read_bytes());physical=audit_physical_model_data(model,frozen=True);assert model['source_solo_revision']==data['model_revision']and physical['effective_threshold']==100.
 code=c/'prepared_physical_evaluation.py';assert file_record(code)['sha256']=='f0a5a43f38cd775ac52e372564089fe7900e234bd7fd39e36ead19c3c203f031';name='Scripts.StructTrain.TimeLearner.prepared_physical_evaluation';spec=importlib.util.spec_from_file_location(name,code);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 job=dict(request['job'],implementation_id=model['implementation_id']);evaluation=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=job['run_id'],source_data=file_record(path),runtime_manifest=common['runtime_manifest'],sdk_source=str(s),worker_origin=dict(root_commit='0c8766b52f011c25d2ab64aa78277163ce081387',path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(code)['sha256']),job=job);write(c/'evaluation-plan.json',evaluation);controls=module.prepare(c/'evaluation-plan.json');write(c/'prepared-baseline.json',dict(controls=str(controls),model_revision=model['model_revision'],threshold=physical['effective_threshold'],source_training_outcome='budget_exhausted'));module.run(controls)
 result=json.loads((b/'jobs'/job['run_id']/'terminal.json').read_bytes());assert result['execution']=='completed'and result['validity']=='valid'and result['complete_observations']==8;assert file_record(source)==record
 write(c/'terminal.json',dict(kind='timelearner_Classic_policy4_DATA2_baseline8',schema_version=1,evaluation=result,source_training_outcome='budget_exhausted',full_source_audit_verified=True,source_unchanged=True,new_Train=False,diagnostic_threshold_candidate_not_yet_executed=True,scientific_verdict=None))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
