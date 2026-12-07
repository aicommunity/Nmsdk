from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/branchns-m40-recognition-r4-20261130';A=B/'source-structured-types-fr139';HEAD='cde0b851a3c156b3c31e6dbadc27b320de9a3884'
sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner import prepared_physical_export as export,prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,CRITERION
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel

def load(p):return json.loads(Path(p).read_bytes())
def write(p,d):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(d,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def guard():
 assert time.monotonic()-begun<43200 and not(C/'cancel.request').exists(),'controller_cancel_or_wall_budget'
 assert shutil.disk_usage(B).free>32*1024**3,'worker_disk_floor'
begun=time.monotonic();stages=[]
try:
 api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid());assert h
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 q=load(C/'request.json');assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
 import subprocess
 assert subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip()==HEAD
 snapshot=source_closure(A);write(C/'source-before.json',snapshot)
 runtime_path=B/'controls/classic-repaired-cap24-win14-fr395/runtime.json';runtime=load(runtime_path);assert runtime['runtime_fingerprint']=='4dca686197bd024f08363dc8dc57956028a2a9f2d73713121f5005e8e81d30e4'
 assert snapshot==runtime['source_closure']and Path(runtime['executable']['path']).name=='NeuroModelerConsole.exe';guard()
 original_runtime_path=runtime_path;original_backend=runtime['windows_backend'];backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py')
 assert backend['sha256']==original_backend['sha256']and backend['size']==original_backend['size'],'backend_bytes_must_be_identical'
 runtime['windows_backend']=backend;runtime['build_flags']=dict(runtime['build_flags'],windows_backend_sha256=backend['sha256']);runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
 assert runtime['runtime_fingerprint']=='4dca686197bd024f08363dc8dc57956028a2a9f2d73713121f5005e8e81d30e4'
 runtime_path=C/'native-runtime.json';write(runtime_path,runtime);write(C/'runtime-backend-binding.json',dict(source_manifest=file_record(original_runtime_path),effective_manifest=file_record(runtime_path),original_backend=original_backend,effective_backend=backend,backend_bytes_identical=True,native_executable_and_libraries_unchanged=True,scientific_runtime_content_unchanged=True))
 write(C/'native-cli.json',inspect_native_cli(runtime,['physical-model-export','physical-model-evaluate'],require_file_source=True,evidence_output=C/'native-cli-owned'))
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 arc=load(C/'source-archive.json');bundle_path=resolve(arc['bundle'],archive);primary=resolve(arc['primary'],archive)
 source=B/'jobs/branchns-m40-source-r4-20261130';source.mkdir();shutil.copyfile(bundle_path,source/'bundle.json');shutil.copyfile(primary,source/'primary.tar.xz');restore_native_bundle(source/'bundle.json',source/'restored')
 solo=source/'restored/actual-solo-DATA.json';assert file_record(solo)['sha256']=='f52fe7c668ceec06d0a987fb7f2c8b0d88fc84fe0d4d35ab3bfd2596fe7e008e'
 source_terminal=load(source/'restored/terminal.json');assert source_terminal['full_primary_data_audit_passed']and source_terminal['training_outcome']=='budget_exhausted'and not source_terminal['completed_boundary']
 model=load(solo);audit_physical_model_data(model);assert model['model_revision']=='c76ba7286fdc542668b4d18d21e38803dc8d391dec0d352b66f738b3696cef20'
 write(C/'source-admission.json',dict(actual_DATA=file_record(solo),archive=arc,source_training_outcome='budget_exhausted',actual_model_epoch=23,original_linux_train_process_reobserved_here=False,full_training_history_archival_pending=True,new_training=False))
 patterns=load(C/'pattern8.json');assert len(patterns)==8 and next(t['pattern_isi']for t in patterns if t['label']=='target')==model['configuration']['model']['initial_isi']
 def edit(phase,data,threshold=None):
  guard();name='branchns-m40-'+phase+'-win14-r4-20261130'
  plan=dict(kind='timelearner_prepared_physical_'+('conversion'if threshold is None else'threshold')+'_plan',schema_version=1,source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(A),python_source=str(A),controls=str(B/'controls'/name),inputs=str(B/'jobs'/(name+'-inputs')),output=str(B/'jobs'/name),job_id=name)
  if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
  else:plan['threshold']=threshold
  p=C/(phase+'-plan.json');write(p,plan);(export.prepare_conversion if threshold is None else export.prepare_threshold)(p);export.run(plan['controls']);terminal=load(B/'jobs'/name/'terminal.json');assert terminal['native_process_completed']and terminal['physical_roundtrip_verified'];stages.append(dict(phase=phase,job_id=name,terminal=terminal));write(C/(phase+'-closed.json'),stages[-1]);return B/'jobs'/name/'native/model.json'
 def evaluate(phase,data):
  guard();name='branchns-m40-'+phase+'-win14-r4-20261130';m=load(data);f=float(m['configuration']['model']['frequency_hz'])
  job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearnerBranch',implementation_id=m['implementation_id'],maximum_model_ticks=8*(2*int(f)+4),run_id=name,coverage_policy='per_trial_windows',criterion=CRITERION,trials=[dict(t,run_id=name,trial_id=name+'/trial-'+str(i),duration=2.,maximum_samples=2*int(f)+5,reset_policy='reset_per_trial',record_threshold_potential=True)for i,t in enumerate(patterns)])
  plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=2,job_id=name,source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(A),worker_origin=dict(root_commit=HEAD,path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=10800))
  p=C/(phase+'-plan.json');write(p,plan);controls=evaluation.prepare(p);evaluation.run(controls);O=B/'jobs'/name;terminal=load(O/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['native_execution_verified']and terminal['frozen_model_verified']and terminal['complete_observations']==8;stages.append(dict(phase=phase,job_id=name,terminal=terminal));write(C/(phase+'-closed.json'),stages[-1]);return O/'native',load(O/'native/job.json'),m
 recognition=edit('conversion',solo);native,job,m=evaluate('baseline',recognition);proposal=propose_physical_same_matrix_threshold(native,job,m);write(C/'threshold-proposal.json',proposal)
 if proposal['status']=='candidate':
  candidate=edit('threshold',recognition,proposal['threshold']);evaluate('confirmation',candidate);evaluate('frozen-test',candidate)
 assert source_closure(A)==snapshot;guard();write(C/'source-after.json',snapshot)
 write(C/'controller-terminal.json',dict(execution='completed',stages=stages,proposal_status=proposal['status'],source_training_outcome='budget_exhausted',source_model_epoch=23,training_completed=False,training_certificate_transferred=False,new_training=False,calibration_protocol='historical_same_matrix',independent_holdout=False,complete_primary_collection_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_training=False,no_automatic_native_retry=True));traceback.print_exc();raise
