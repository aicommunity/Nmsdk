from pathlib import Path
import os,sys,json,time,subprocess,hashlib,threading,traceback,unittest,io
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
def need(v,why):
 if not v:raise RuntimeError(why)
def write(p,v):return write_json_record(p,v,output_root=O)['file']
need(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and not O.exists(),'fresh_Ns_cadence_preflight_required');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
while pool.inspect()['reserved']['slots']:
 need(time.monotonic()-start<18000 and not(C/'cancel.request').exists(),'Ns_preflight_slot_wait');time.sleep(5)
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(Path(q['source_manifest']['path']).parent,'read'),(Path(q['model']['path']).parent,'read'),(Path(q['source_catalogue']['path']).parent,'read'),(O,'write')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=32*1024**2));stop=threading.Event();errors=[]
try:
 O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 def watch():
  while not stop.wait(10):
   try:
    need(_allocated_output_bytes(O)<=32*1024**2 and not(C/'cancel.request').exists(),'Ns_preflight_bound');pool.heartbeat(lease['token'],ttl_seconds=1200)
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 for key in ['source_catalogue','source_manifest','model','runtime']:need(file_record(Path(q[key]['path']))==q[key],'Ns_preflight_source_changed:'+key)
 catalogue=json.loads(Path(q['source_catalogue']['path']).read_bytes());case=next(x for x in catalogue['cases']if x['profile_id']=='tau_h0_cquarter');need(case['source_training_outcome']=='budget_exhausted'and case['complete_observations']==24,'Ns_source_outcome_or_observation_count');M=Path(q['source_manifest']['path']);m=json.loads(M.read_bytes());need(inspect(M.parent/'process/contained')['all_processes_closed']and audit_run_manifest(M)['run_evidence_consistent']and m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'],'Ns_source_Test_not_closed');job=M.parent/'native/job.json';original=json.loads(job.read_bytes());model=original['source_model_data'];need(json.loads(Path(q['model']['path']).read_bytes())==model and model['model_revision']==q['model_revision']and audit_physical_model_data(model,frozen=True)['effective_threshold']==q['threshold'],'Ns_source_model_or_threshold_mismatch')
 os.environ.update(TIMELEARNER_CADENCE_JOB=str(job),TIMELEARNER_CADENCE_RUNTIME=q['runtime']['path']);import tempfile;testtmp=O/'test-tmp';testtmp.mkdir();tempfile.tempdir=str(testtmp);suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_frozen_cadence_campaign');log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);write(O/'tests.json',dict(testsRun=result.testsRun,skipped=len(result.skipped),failures=len(result.failures),errors=len(result.errors),log=log.getvalue(),actual_fixture=file_record(job),new_Native_calls=0));need(result.wasSuccessful()and result.testsRun==3 and not result.skipped,'Ns_actual_cadence_test_gate')
 source=write(O/'source-catalogue.json',dict(kind='timelearner_frozen_profile_campaign_source',schema_version=1,profile_id='tau_h0_cquarter',source_training_outcome='budget_exhausted',training_completed=False,training_certificate_transferred=False,full_primary_catalogue=q['source_catalogue'],frozen_Test_manifest=q['source_manifest'],model=q['model'],model_revision=q['model_revision'],threshold=q['threshold'],same_matrix=True,independent_holdout=False,counts=m['analysis']['metrics']['pooled_counts'],new_Train=False,new_threshold_selection=False,native_execution_reattested=False,scientific_verdict=None))
 need(not errors and _source_snapshot(A,q['actor_commit'])==before,'Ns_preflight_actor_changed');write(O/'terminal.json',dict(execution='completed',testsRun=result.testsRun,skipped=len(result.skipped),actor_commit=q['actor_commit'],source_catalogue=source,new_Native_calls=0))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(15)
 pool.release(lease['token'],note='Actual Ns model cadence preflight ended without Native.')
