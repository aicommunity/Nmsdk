from pathlib import Path
import sys,os,json,time,traceback,datetime
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');actor=b/'source-data-conversion-diagnostic-fn34';head='1e605fd6ef8dba76a42970739805d454a2411734';sys.path.insert(0,str(actor));c=b/'controls/win14-q3-recognition-launch-fq87';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
from Scripts.StructTrain.TimeLearner import prepared_physical_export as export,prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
try:
 api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid());assert h
 try:write(c/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 _actor(actor,head);source=b/'jobs/win14-q3-source-fq87';admission=source/'admission.json';write(c/'waiting.json',dict(reason='await_verified_actual_epoch22_DATA_after_independent_full_Train_audit',source=str(admission),maximum_wait_seconds=1800));begun=time.monotonic()
 while not admission.is_file():
  assert time.monotonic()-begun<1800,'source_admission_wait_timeout';time.sleep(5)
 d=load(admission);solo=source/'physical-model-DATA.json';assert file_record(solo)==d['source_data'];assert d['source_training_outcome']=='budget_exhausted'and d['source_model_epoch']==22 and d['prior_history_epoch']==21 and not d['training_completed'];model=load(solo);audit_physical_model_data(model);assert model['model_revision']=='b1430c16b95da83567a01dcd314dbec36c92d2f6965308119ba66b0e14d0f2fc'and model['source_boundary']['kind']=='timelearner_stopped_state'and not model['configuration']['model']['branch'];write(c/'source-admission-readback.json',d)
 runtime=b/'controls/branch-a71-conversion-diagnostic-launch-fn34/runtime.json';sdk=load(runtime)['windows_source_root'];stages=[]
 def edit(phase,data,threshold=None):
  name='classic-win14-q3-'+phase+'-win8-fq87';plan=dict(kind='timelearner_prepared_physical_'+('conversion'if threshold is None else'threshold')+'_plan',schema_version=2,worker_root=str(b),source_data=file_record(data),runtime_manifest=file_record(runtime),sdk_source=sdk,python_source=str(actor),controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name)
  if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
  else:plan['threshold']=threshold
  p=c/(phase+'-plan.json');write(p,plan);(export.prepare_conversion if threshold is None else export.prepare_threshold)(p);export.run(plan['controls']);output=b/'jobs'/name;terminal=load(output/'terminal.json');assert terminal['physical_roundtrip_verified'];stages.append(dict(phase=phase,job_id=name,output=str(output),terminal=terminal));write(c/(phase+'-closed.json'),stages[-1]);return output/'native/model.json'
 def evaluate(phase,data):
  name='classic-win14-q3-'+phase+'-win8-fq87';old=load(b/'jobs/classic-q3-port-source-fq53/restored/job.json');job={k:v for k,v in old.items()if k not in ('sha256','source_model_data')};job['run_id']=name;job['trials']=[dict(t,run_id=name,trial_id=name+'/trial-'+str(i))for i,t in enumerate(old['trials'])]
  plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=3,worker_root=str(b),job_id=name,source_data=file_record(data),runtime_manifest=file_record(runtime),sdk_source=sdk,worker_origin=dict(root_commit=head,path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=10800));p=c/(phase+'-plan.json');write(p,plan);controls=evaluation.prepare(p);evaluation.run(controls);output=b/'jobs'/name;terminal=load(output/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['native_execution_verified']and terminal['frozen_model_verified']and terminal['complete_observations']==8;stages.append(dict(phase=phase,job_id=name,output=str(output),terminal=terminal));write(c/(phase+'-closed.json'),stages[-1]);return output/'native',load(output/'native/job.json'),load(data)
 recognition=edit('conversion',solo);native,job,model=evaluate('baseline',recognition);proposal=propose_physical_same_matrix_threshold(native,job,model);write(c/'threshold-proposal.json',proposal)
 if proposal['status']=='candidate':
  candidate=edit('threshold',recognition,proposal['threshold']);evaluate('confirmation',candidate)
 _actor(actor,head);write(c/'controller-terminal.json',dict(execution='completed',stages=stages,proposal_status=proposal['status'],source_training_outcome='budget_exhausted',source_model_epoch=22,prior_history_epoch=21,training_completed=False,new_training=False,calibration_protocol='historical_same_matrix',independent_holdout=False,complete_primary_collection_pending=True,scientific_verdict=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
