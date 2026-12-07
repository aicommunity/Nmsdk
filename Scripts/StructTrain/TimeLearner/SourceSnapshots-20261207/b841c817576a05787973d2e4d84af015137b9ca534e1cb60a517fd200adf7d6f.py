from pathlib import Path
import datetime,gc,hashlib,io,json,os,shutil,sys,time,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest,run_job
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.frozen_fourth_reset_control import declare_job,condition,analyze_pair

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();before=_source_snapshot(A,q['actor_commit']);arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);bundle=load(resolve(cat['bundle'],arc));data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';source=data/'experiments/timelearner/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4'/(q['case']+'-frozen-test');models=list((source/'input/source').glob('*.json'));assert len(models)==1;model_path=models[0];job_path=source/'native/job.json';source_runtime=source/'process/runtime.json';records={}
for p in [job_path,model_path,source_runtime,source/'run-manifest.json']:
 record=file_record(p);member='source-2/'+q['case']+'-frozen-test/'+p.relative_to(source).as_posix();assert bundle['members'][member]==dict(bytes=record['size'],sha256=record['sha256']);records[str(p)]=record
sdk=Path(q['sdk']);runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256']and source_closure(sdk)==load(runtime)['source_closure'];pool=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'];lease=pool.reserve(q['job_id']+'-validation',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(O,'write')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=64*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));started=time.monotonic();outputs=[]
try:
 assert audit_run_manifest(source/'run-manifest.json')['run_evidence_consistent'];os.environ['TIMELEARNER_FOURTH_RESET_JOB']=str(job_path);os.environ['TIMELEARNER_FOURTH_RESET_RUNTIME']=str(source_runtime);stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_frozen_fourth_reset_control');result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),successful=result.wasSuccessful(),log=stream.getvalue(),fixtures=records);write(O/'protocol-tests.json',tests);assert tests['testsRun']==8 and tests['successful']and not tests['skipped'];source_manifest=load(source/'run-manifest.json');assert source_manifest['analysis']['metrics']['validity']=='valid';write(O/'source-archive-bindings.json',dict(catalogue=cr,source_records=records,source_counts=source_manifest['analysis']['metrics']['pooled_counts'],new_native_attestation_of_original_worker=False));original=load(job_path);assert load(model_path)==original['source_model_data'];pool.release(lease['token'],note='Eight real-model protocol tests passed; metadata preparation releases the sole slot before Native.');lease=None
 for order in ['target_first','foil_first']:
  key=q['job_id']+'-'+order.replace('_','-');out=B/'readbacks'/key;outputs.append(out);job,design=declare_job(original,key,order=order);jp=O/(order+'-job.json');write(jp,job);write(O/(order+'-design.json'),design);write(O/(order+'-condition.json'),condition(job,design,load(runtime)));lease=pool.reserve(key,coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(sdk,'read'),(source,'read'),(Path(load(runtime)['executable']['path']).parent,'read'),(O,'write'),(out,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=q['maximum_output_bytes']));write(O/(order+'-reservation.json'),lease);(O/'progress.json').write_text(json.dumps(dict(order=order,phase='native-running',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));last=[0.]
  def monitor(state=None):
   if time.monotonic()-last[0]<2:return
   last[0]=time.monotonic()
   if time.monotonic()-started>q['whole_wall_seconds']-120:raise RuntimeError('fourth_reset_whole_wall_budget')
   if(C/'cancel.request').exists():raise RuntimeError('fourth_reset_cancel_requested')
   if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('fourth_reset_disk_floor')
   if _allocated_output_bytes(O)+sum(_allocated_output_bytes(p)for p in outputs if p.exists())>q['maximum_output_bytes']:raise RuntimeError('fourth_reset_output_budget')
   pool.heartbeat(lease['token'],ttl_seconds=900)
  try:
   r=run_job('physical-model-evaluate',jp,model_path,runtime,out,q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=monitor);assert r['execution']=='completed'and r['validity']=='valid'and r['analysis']['frozen_model_verified']and len(r['analysis']['metrics']['trials'])==2;write(O/(order+'-result.json'),dict(counts=r['analysis']['metrics']['pooled_counts'],execution=file_record(out/'native/execution.json'),run_manifest=file_record(out/'run-manifest.json'),frozen_model_verified=True))
  finally:
   if not(out/'process/contained/request.json').exists()or inspect(out/'process/contained')['all_processes_closed']:
    pool.release(lease['token'],note='Declared fourth-impulse control Native group closed; no training or threshold change.');lease=None
 proof=analyze_pair(*(p/'native'for p in outputs));write(O/'causal-control-result.json',proof);assert _source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr and file_record(catalogue)==cr and all(file_record(Path(p))==rec for p,rec in records.items());write(O/'terminal.json',dict(execution='completed',case=q['case'],result=file_record(O/'causal-control-result.json'),source_catalogue=cr,positive_controls=proof['all_original_target_positive_controls_passed'],comparable_prefix=proof['first_trial_preintervention_response_preserved'],fourth_necessity_disproved=proof['original_fourth_necessary_for_any_response_disproved'],training_performed=False,threshold_selected=False,source_Train_outcome_not_reclassified=True,independent_holdout=False,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_untouched=True,no_automatic_Native_retry=True,training_performed=False));raise
finally:
 if lease is not None and not any((p/'process/contained/request.json').is_file()and not inspect(p/'process/contained')['all_processes_closed']for p in outputs):pool.release(lease['token'],note='Closed protocol preparation or Native group; see explicit failure if any.')
