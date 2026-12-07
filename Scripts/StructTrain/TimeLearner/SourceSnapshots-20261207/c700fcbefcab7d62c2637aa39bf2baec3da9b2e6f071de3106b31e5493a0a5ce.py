from pathlib import Path
import datetime,importlib.util,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);source=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
api,k=_kernel();write(c/'queue-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 r=json.loads((c/'request.json').read_bytes());assert source_closure(source)['root']['head']=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'
 gate=b/'jobs/windows-DATA3-sdk43-native-dh15';expected=json.loads((b/'controls/physical-threshold-DATA3-sdk43-win-dg21/cohort.json').read_bytes())['expected_test_ids'];assert len(set(expected))==43
 audit=audit_junit(gate/'native-gate/native.xml',expected);assert audit['assertion_status']=='passed'
 p=json.loads((gate/'native-gate/process/result.json').read_bytes());assert p['all_processes_closed']and p['execution']=='completed'and not live(api,k,json.loads((gate/'native-gate/process/owned-process.json').read_bytes()))
 for name in ('windows-large-Branch-DATA2-local-identity-di12','windows-large-Branch-DATA3-fixed-threshold-di12'):
  out=b/'jobs'/name;t=json.loads((out/'terminal.json').read_bytes());p=json.loads((out/'process-result.json').read_bytes());assert t['physical_roundtrip_verified']and p['all_processes_closed']and p['execution']=='completed'
  for owner in out.rglob('owned-process.json'):assert not live(api,k,json.loads(owner.read_bytes()))
 model_path=b/'jobs/windows-large-Branch-DATA3-fixed-threshold-di12/native/model.json';model=json.loads(model_path.read_bytes());a=audit_physical_model_data(model,frozen=True)
 assert model['model_revision']==r['model_revision']and model['sha256']==r['model_document_sha256']and file_record(model_path)['sha256']==r['model_file_sha256']and a['effective_threshold']==r['fixed_threshold']
 write(c/'admission.json',dict(native43=audit,DATA2_and_DATA3_native_roundtrips_closed=True,model_file=file_record(model_path),full_history_not_loaded=True,prior_parent_strict_SHA_rejection_preserved=True,scientific_verdict=None))
 name='Scripts.StructTrain.TimeLearner.prepared_physical_evaluation';loader=importlib.util.spec_from_file_location(name,c/'prepared_physical_evaluation.py');module=importlib.util.module_from_spec(loader);sys.modules[name]=module;loader.loader.exec_module(module)
 assert file_record(c/'prepared_physical_evaluation.py')['sha256']==r['worker_origin']['sha256']
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=r['job']['run_id'],source_data=file_record(model_path),runtime_manifest=file_record(b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json'),sdk_source=str(source),worker_origin=r['worker_origin'],job=r['job'])
 write(c/'plan.json',plan);controls=module.prepare(c/'plan.json');write(c/'prepared.json',dict(controls=str(controls),run_id=r['job']['run_id'],observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 module.run(controls)
 out=b/'jobs'/r['job']['run_id'];t=json.loads((out/'terminal.json').read_bytes());assert t['execution']=='completed'and t['validity']=='valid'and t['complete_observations']==8
 write(c/'terminal.json',dict(evaluation=t,source_training_outcome='budget_exhausted',training_certificate_transferred=False,calibration_confirmed=False,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
