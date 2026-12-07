from pathlib import Path
import datetime,hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 control=b/'controls/classic-third-pulse-sensitivity-dn32';job=b/'jobs/classic-policy4-third-pulse-eight-dn32';native=job/'native';out=b/'controls/Classic-third-pulse-primary-do10'
 assert not out.exists() and not live(api,k,load(control/'owner.json'))
 assert all(not live(api,k,load(p))for p in job.rglob('owned-process.json'))
 terminal=load(control/'terminal.json');assert terminal['source_unchanged']and not terminal['new_Train']and terminal['target_comparison']['response_preserved']
 assert terminal['evaluation']['validity']=='valid'and terminal['evaluation']['frozen_model_verified']
 _artifact_records(native,load(native/'execution.json'))
 spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');model=load(native/'model.json')
 metrics=score_physical_model_data_evaluation(spec,observations,model);assert metrics==load(job/'audit.json')['metrics']
 timing=summarize_trial_timing(spec,observations,metrics);assert timing==load(control/'timing.json')
 assert metrics['pooled_counts']==terminal['evaluation']['counts']and len(observations)==8
 out.mkdir();write(out/'recomputed.json',dict(metrics=metrics,timing=timing,source_terminal=terminal,native_artifact_reverification=True,no_new_native_execution=True))
 files={}
 for root,prefix in [(control,'controls'),(job,'science')]:
  for p in root.rglob('*'):
   if '.git'in p.relative_to(root).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[prefix+'/'+p.relative_to(root).as_posix()]=p
 files['analysis/recomputed.json']=out/'recomputed.json'
 total=sum(p.stat().st_size for p in files.values());assert total<1024**3,'source_exceeds_declared_pack_limit'
 bundle=create_native_bundle(files,out/'package',dictionary_bytes=8*1024**2,deduplicate_content=True)
 restored=restore_native_bundle(out/'package/bundle.json',out/'independent-restored')
 rn=out/'independent-restored/science/native';_artifact_records(rn,load(rn/'execution.json'))
 rs,ro=load_physical_model_data_evaluation(rn/'evaluation.json');rm=load(rn/'model.json');assert score_physical_model_data_evaluation(rs,ro,rm)==metrics
 result=dict(kind='timelearner_Classic_third_pulse_closed_primary_archive',schema_version=1,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),primary=file_record(out/'package/primary.tar.xz'),bundle=file_record(out/'package/bundle.json'),members=len(files),expanded_bytes=total,restoration=restored,counts=metrics['pooled_counts'],timing=timing,target_comparison=terminal['target_comparison'],model_revision=model['model_revision'],fixed_threshold=metrics['effective_threshold'],native_artifacts_reverified=True,restored_metrics_recomputed_equal=True,all_owned_native_processes_closed=True,new_Train=False,calibration_performed=False,independent_holdout=False,new_positive_classes=0,visual_acceptance_complete=False,scientific_verdict=None)
 write(out/'terminal.json',result);print(json.dumps(result))
except BaseException as error:print(json.dumps(dict(operation_error=str(error),traceback=traceback.format_exc())))
