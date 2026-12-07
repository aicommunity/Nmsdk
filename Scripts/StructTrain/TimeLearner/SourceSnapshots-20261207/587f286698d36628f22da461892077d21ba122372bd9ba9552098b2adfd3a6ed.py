from pathlib import Path
from copy import deepcopy
import datetime,hashlib,json,os,shutil,sys,time,traceback,ctypes,uuid,unittest
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic20k-calibration-resume-20261130';A=B/'source-large-observation-calibration-20261130';HEAD='5b9d6405bd10276372cd9dabb48be0ba950c0de0';sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner import prepared_physical_export as export,prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli

def load(p):return json.loads(Path(p).read_bytes())
def write(p,d):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(d,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
begun=time.monotonic();stages=[];whole=None

def guard():
 assert time.monotonic()-begun<68400 and not(C/'cancel.request').exists(),'controller_wall_budget_or_cancel'
 assert shutil.disk_usage(B).free>=32*1024**3,'worker_disk_floor'
try:
 api,k=_kernel();mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=20*1024**3,'controller_actual_free_memory'
 whole_name='Local\\TimeLearnerController-'+str(uuid.uuid4());whole=api.create_job(None,whole_name);api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=16*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));actual=api.limits(whole);assert actual['memory_bytes']==16*1024**3 and actual['maximum_processes']==128
 write(C/'whole-controller-limits.json',dict(job_name=whole_name,actual_limits=actual,includes_nested_native_jobs=True,kill_on_self_handle_close=False,outer_wall_limit='Task Scheduler20h; controller budget19h'))
 h=k.OpenProcess(0x101000,False,os.getpid());assert h
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 q=load(C/'request.json');assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];before=_source_snapshot(A,HEAD);write(C/'actor-before.json',before)
 old=B/'controls/win8-classic20k-reuse-preparation-fr1698';old_owner=load(old/'owner.json');matrix=B/'jobs/Win8-Cold-frequency-envelope-v2-fr1621';assert not live(api,k,old_owner)and not live(api,k,load(matrix/'owner.json'))
 native=B/'jobs/win8-classic20k-reuse-preparation-fr1698-baseline/native';powner=load(native.parent/'process/owned-process.json');assert not live(api,k,powner)and _group_closed(api,k,powner);terminal=load(native.parent/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8 and terminal['frozen_model_verified']and terminal['native_execution_verified']
 original_runtime_path=matrix/'runtime.json';original=load(original_runtime_path);SDK=Path(original['windows_source_root']);assert source_closure(SDK)==original['source_closure'];runtime=deepcopy(original);backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py');runtime['windows_backend']=backend;runtime['build_flags']=dict(runtime['build_flags'],windows_backend_sha256=backend['sha256']);runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);runtime_path=C/'native-runtime.json';write(runtime_path,runtime)
 write(C/'runtime-binding.json',dict(original_runtime=file_record(original_runtime_path),effective_runtime=file_record(runtime_path),original_backend=original['windows_backend'],effective_backend=backend,native_executable_and_libraries_unchanged=True,supervision_code_changed=backend['sha256']!=original['windows_backend']['sha256']))
 write(C/'native-cli.json',inspect_native_cli(runtime,['physical-model-export','physical-model-evaluate'],require_file_source=True,evidence_output=C/'cli-owned'))
 base_model=native/'model.json';model=load(base_model);audit_physical_model_data(model,frozen=True);assert model['model_revision']=='3535751ce51411472b103de86554cf184fb22520bd6c596311e45d313775e1cf'and model['configuration']['model']['frequency_hz']==20000
 write(C/'source-baseline.json',dict(execution=file_record(native/'execution.json'),model=file_record(base_model),original_closed_terminal=file_record(native.parent/'terminal.json'),new_Train=False,new_baseline=False,original_native_owner=powner,original_native_group_closed=True,source_Train_outcome='budget_exhausted',original_failed_controller=file_record(old/'exception.json')))
 os.environ.update(TIMELEARNER_LARGE_THRESHOLD_BASELINE=str(native),TIMELEARNER_LARGE_THRESHOLD_PROPOSAL_OUTPUT=str(C/'threshold-proposal.json'))
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_physical_threshold_proposal'),unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_physical_threshold_large_recorded')]);assert suite.countTestCases()==11
 with(C/'unittest.log').open('x',encoding='utf8')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 validation=dict(testsRun=result.testsRun,errors=len(result.errors),failures=len(result.failures),skipped=len(result.skipped),successful=result.wasSuccessful());write(C/'validation.json',validation);assert validation==dict(testsRun=11,errors=0,failures=0,skipped=0,successful=True);guard()
 proposal=load(C/'threshold-proposal.json')
 def edit_threshold(data,threshold):
  guard();name='classic20k-threshold-resume-20261130';plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=2,worker_root=str(B),source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(SDK),python_source=str(A),controls=str(B/'controls'/name),inputs=str(B/'jobs'/(name+'-inputs')),output=str(B/'jobs'/name),job_id=name,threshold=threshold);p=C/'threshold-plan.json';write(p,plan);export.prepare_threshold(p);export.run(plan['controls']);O=B/'jobs'/name;t=load(O/'terminal.json');assert t['native_process_completed']and t['physical_roundtrip_verified'];stages.append(dict(phase='threshold',job_id=name,terminal=t));write(C/'threshold-closed.json',stages[-1]);return O/'native/model.json'
 def evaluate(phase,data):
  guard();name='classic20k-'+phase+'-resume-20261130';old_job=load(native/'job.json');job={key:value for key,value in old_job.items()if key not in ['sha256','source_model_data']};job['run_id']=name;job['trials']=[dict(t,run_id=name,trial_id=name+'/trial-'+str(i))for i,t in enumerate(old_job['trials'])]
  plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=3,worker_root=str(B),job_id=name,source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(SDK),worker_origin=dict(root_commit=HEAD,path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=18000));p=C/(phase+'-plan.json');write(p,plan);controls=evaluation.prepare(p);evaluation.run(controls);O=B/'jobs'/name;t=load(O/'terminal.json');assert t['execution']=='completed'and t['validity']=='valid'and t['frozen_model_verified']and t['native_execution_verified']and t['complete_observations']==8;stages.append(dict(phase=phase,job_id=name,terminal=t));write(C/(phase+'-closed.json'),stages[-1])
 selected=base_model
 if proposal['status']=='candidate':selected=edit_threshold(base_model,proposal['threshold']);evaluate('confirmation',selected)
 evaluate('frozen-test',selected);assert _source_snapshot(A,HEAD)==before;guard();write(C/'actor-after.json',before);write(C/'controller-terminal.json',dict(execution='completed',stages=stages,proposal_status=proposal['status'],source_Train_outcome='budget_exhausted',source_completed_boundary=False,source_baseline_recomputed=False,new_Train=False,calibration_protocol='historical_same_matrix',independent_holdout=False,training_certificate_transferred=False,complete_primary_archival_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_Train_retry=True,no_baseline_retry=True));traceback.print_exc();raise
