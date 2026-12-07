from pathlib import Path
from copy import deepcopy
import ctypes,datetime,hashlib,json,os,shutil,sys,time,traceback,uuid,msvcrt
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent
q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);HEAD=q['actor_commit'];sys.path.insert(0,str(A))
log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner import prepared_physical_export as export,prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,CRITERION
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
begun=time.monotonic();stages=[];preparation_lock=None
def guard():
 assert time.monotonic()-begun<q['maximum_whole_seconds'] and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=32*1024**3
 roots=[C]+[p for p in (B/'jobs').iterdir()if p.is_dir()and p.name.startswith(q['job_id']+'-')];assert sum(live_output_bytes(p)for p in roots)<=q['maximum_new_bytes']
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=12*1024**3
 whole=api.create_job(None,'Local\\TimeLearnerStudy-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=12*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'whole-controller-limits.json',api.limits(whole))
 h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,HEAD);write(C/'actor-before.json',before)
 for path,identity in q['closed_predecessor_owners'].items():assert load(Path(path))==identity and not live(api,k,identity)
 source_runtime=Path(q['runtime_manifest']['path']);assert file_record(source_runtime)==q['runtime_manifest'];original=load(source_runtime);SDK=Path(original['windows_source_root']);assert source_closure(SDK)==original['source_closure'];runtime=deepcopy(original);backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py');assert backend['sha256']==original['windows_backend']['sha256'];runtime['windows_backend']=backend;runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);assert runtime['runtime_fingerprint']==original['runtime_fingerprint'];runtime_path=C/'native-runtime.json';write(runtime_path,runtime);write(C/'runtime-binding.json',dict(source_manifest=file_record(source_runtime),effective_manifest=file_record(runtime_path),native_runtime_unchanged=True,backend_bytes_identical=True))
 preparation_lock=(B/'locks/worker.lock').open('a+b');preparation_lock.seek(0)
 if(B/'locks/worker.lock').stat().st_size==0:preparation_lock.write(b'0');preparation_lock.flush();preparation_lock.seek(0)
 msvcrt.locking(preparation_lock.fileno(),msvcrt.LK_NBLCK,1)
 P=B/'jobs'/(q['job_id']+'-preparation');assert not P.exists();P.mkdir();archive=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(archive);assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
 rp=archive/q['independent_reader_catalogue']['relative'];rr=file_record(rp);assert rr['sha256']==q['independent_reader_catalogue']['sha256'];rc=load(rp);assert rc['full_primary_audit_passed']and rc['training_outcome']=='budget_exhausted'and rc['archive_members_verified']==7665;packet=P/'reader-packet';packet.mkdir();shutil.copyfile(resolve(rc['bundle'],archive),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',rc['primary']);restoration=restore_native_bundle(packet/'bundle.json',P/'independent-reader');assert restoration['archive_members_verified']==rc['members'];write(P/'reader-restoration.json',restoration)
 proof=load(P/'independent-reader/reader/train-production-audit.json');assert proof['training_audit']['package_digest_verified']and proof['training_outcome']=='budget_exhausted'and proof['completed_boundary']is False
 source_archive=archive/q['original_primary_catalogue']['relative'];sr=file_record(source_archive);assert sr['sha256']==q['original_primary_catalogue']['sha256'];sc=load(source_archive);assert sc['closed_native_groups_reobserved']and sc['SDK_included'];inventory=load(resolve(sc['bundle'],archive))['members'];resolve(sc['primary'],archive)
 N=Path(q['source_native']);original=file_record(N/'execution.json');job_record=file_record(N/'job.json');assert original==q['source_execution']and job_record==q['source_job'];execution=load(N/'execution.json');assert execution['execution']=='completed'and execution['training_outcome']==proof['training_outcome']==q['source_Train_outcome']and execution['completed_boundary']is False and execution['model_revision']==proof['training_audit']['model_revision']==q['source_model_revision'];job=load(N/'job.json');assert job['sha256']==execution['job_sha256']==q['source_job_digest']
 for name in ['execution.json','job.json',execution['package_path']]:
  rec=file_record(N/name);assert inventory['closed-case/train/native/'+name]==dict(bytes=rec['size'],sha256=rec['sha256'])
 for phase in ['preflight','train']:
  owner=load(N.parent.parent/phase/'process/owned-process.json');assert not live(api,k,owner)and _group_closed(api,k,owner)
 package=N/execution['package_path'];rec=file_record(package);solo=P/'actual-solo-DATA.json';projection=project_file(package,solo,expected_bytes=rec['size'],expected_sha256=rec['sha256'],maximum_source_bytes=q['maximum_source_package_bytes'],maximum_output_bytes=128*1024**2);write(P/'physical-projection.json',projection);model=load(solo);audit_physical_model_data(model);assert model['model_revision']==q['source_model_revision']and not model['certificate']and not model['configuration']['model']['branch'];write(C/'source-admission.json',dict(actual_DATA=file_record(solo),source_execution=original,source_job=job_record,independent_reader_catalogue=rr,original_primary_catalogue=sr,original_full_primary_audit_passed=True,source_Train_outcome=q['source_Train_outcome'],source_completed_boundary=False,new_Train=False,training_certificate_transferred=False,all_source_primary_bytes_retained=True));del job,execution,proof;msvcrt.locking(preparation_lock.fileno(),msvcrt.LK_UNLCK,1);preparation_lock.close();preparation_lock=None
 write(C/'native-cli.json',inspect_native_cli(runtime,['physical-model-export','physical-model-evaluate'],require_file_source=True,evidence_output=C/'cli-owned'))
 patterns=load(C/'pattern8.json');assert len(patterns)==8 and next(t['pattern_isi']for t in patterns if t['label']=='target')==model['configuration']['model']['initial_isi']
 def edit(phase,data,threshold=None):
  guard();name=q['job_id']+'-'+phase;plan=dict(kind='timelearner_prepared_physical_'+('conversion'if threshold is None else'threshold')+'_plan',schema_version=2,worker_root=str(B),source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(SDK),python_source=str(A),controls=str(B/'controls'/name),inputs=str(B/'jobs'/(name+'-inputs')),output=str(B/'jobs'/name),job_id=name)
  if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
  else:plan['threshold']=threshold
  p=C/(phase+'-plan.json');write(p,plan);(export.prepare_conversion if threshold is None else export.prepare_threshold)(p);export.run(plan['controls']);O=B/'jobs'/name;t=load(O/'terminal.json');assert t['native_process_completed']and t['physical_roundtrip_verified'];stages.append(dict(phase=phase,job_id=name,terminal=t));write(C/(phase+'-closed.json'),stages[-1]);return O/'native/model.json'
 def evaluate(phase,data):
  guard();name=q['job_id']+'-'+phase;m=load(data);f=float(m['configuration']['model']['frequency_hz']);job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class=q['owner_class'],implementation_id=m['implementation_id'],maximum_model_ticks=8*(2*int(f)+4),run_id=name,coverage_policy='per_trial_windows',criterion=CRITERION,trials=[dict(t,run_id=name,trial_id=name+'/trial-'+str(i),duration=2.,maximum_samples=2*int(f)+5,reset_policy='reset_per_trial',record_threshold_potential=True)for i,t in enumerate(patterns)])
  plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=3,worker_root=str(B),job_id=name,source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(SDK),worker_origin=dict(root_commit=HEAD,path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=q['native_evaluation_wall_seconds']));p=C/(phase+'-plan.json');write(p,plan);controls=evaluation.prepare(p);evaluation.run(controls);O=B/'jobs'/name;t=load(O/'terminal.json');assert t['execution']=='completed'and t['validity']=='valid'and t['frozen_model_verified']and t['native_execution_verified']and t['complete_observations']==8;stages.append(dict(phase=phase,job_id=name,terminal=t));write(C/(phase+'-closed.json'),stages[-1]);return O/'native',load(O/'native/job.json'),m
 recognition=edit('conversion',solo);native,job,m=evaluate('baseline',recognition);proposal=propose_physical_same_matrix_threshold(native,job,m);write(C/'threshold-proposal.json',proposal);selected=recognition
 if proposal['status']=='candidate':selected=edit('threshold',recognition,proposal['threshold']);evaluate('confirmation',selected)
 evaluate('frozen-test',selected);assert _source_snapshot(A,HEAD)==before;write(C/'actor-after.json',before);guard();write(C/'controller-terminal.json',dict(execution='completed',stages=stages,proposal_status=proposal['status'],source_Train_outcome=q['source_Train_outcome'],source_completed_boundary=False,new_Train=False,calibration_protocol='historical_same_matrix',evaluation_role='diagnostic_stopped_Train',independent_holdout=False,training_certificate_transferred=False,complete_primary_archival_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_Train_retry=True));traceback.print_exc();raise

finally:
 if preparation_lock:
  try:preparation_lock.seek(0);msvcrt.locking(preparation_lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:preparation_lock.close()
