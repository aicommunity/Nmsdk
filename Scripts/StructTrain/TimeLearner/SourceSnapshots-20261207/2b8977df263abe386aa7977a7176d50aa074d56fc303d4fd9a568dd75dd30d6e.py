from pathlib import Path
import importlib.util,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=load(c/'request.json');prior=b/'jobs/classic-policy4-data3-midgap-eight-dk10';terminal=load(prior/'terminal.json');assert terminal['execution']=='completed'and terminal['complete_observations']==8 and terminal['frozen_model_verified'];assert all(not live(api,k,load(p))for p in prior.rglob('owned-process.json'))
 source=prior/'native/model.json';before=file_record(source);model=load(source);assert model['sha256']==request['source_model_document_sha256']and model['model_revision']==request['source_model_revision'];assert audit_physical_model_data(model,frozen=True)['effective_threshold']==request['fixed_threshold'];original=load(prior/'native/job.json')
 for leaf,origin in request['sources'].items():assert file_record(c/leaf)['sha256']==origin['sha256']
 modules={}
 for leaf,name in [('frozen_duration_holdout.py','Scripts.StructTrain.TimeLearner.frozen_duration_holdout'),('prepared_physical_evaluation.py','Scripts.StructTrain.TimeLearner.prepared_physical_evaluation')]:
  spec=importlib.util.spec_from_file_location(name,c/leaf);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);modules[leaf]=module
 assert file_record(c/'prepared_physical_evaluation.py')['sha256']=='f0a5a43f38cd775ac52e372564089fe7900e234bd7fd39e36ead19c3c203f031'
 protocol=load(c/'protocol.json');trials,design=modules['frozen_duration_holdout.py'].declare_trials(original,request['run_id'],protocol);assert len(trials)==8 and design['new_foil_trials']==7 and design['target_position']==5
 job={k:v for k,v in original.items()if k not in ('sha256','source_model_data')};job.update(run_id=request['run_id'],trials=trials);write(c/'predeclared-design.json',design)
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=request['run_id'],source_data=before,runtime_manifest=file_record(b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json'),sdk_source=str(s),worker_origin=dict(root_commit='0c8766b52f011c25d2ab64aa78277163ce081387',path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(c/'prepared_physical_evaluation.py')['sha256']),job=job);write(c/'evaluation-plan.json',plan);module=modules['prepared_physical_evaluation.py'];controls=module.prepare(c/'evaluation-plan.json');write(c/'prepared.json',dict(controls=str(controls),source_model_revision=model['model_revision'],threshold=request['fixed_threshold'],design=design));module.run(controls)
 result=load(b/'jobs'/request['run_id']/'terminal.json');assert result['execution']=='completed'and result['validity']=='valid'and result['complete_observations']==8 and result['threshold']==request['fixed_threshold']and result['model_revision']==request['source_model_revision'];assert file_record(source)==before
 write(c/'terminal.json',dict(kind='timelearner_Classic_policy4_fixed_threshold_negative_holdout_result',schema_version=1,evaluation=result,design=design,source_unchanged=True,source_training_outcome='budget_exhausted',threshold_selected_on_original_matrix=True,new_Train=False,calibration_performed=False,independence_scope=request['independence_scope'],scientific_verdict=None))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
