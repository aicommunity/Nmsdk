from pathlib import Path
import os,sys,json,datetime,hashlib,subprocess,shutil,time,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_reader_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');begun=time.monotonic();predecessor=B/'readbacks'/q['predecessor_publication']
while not(predecessor/'terminal.json').is_file():
 require(not(predecessor/'failure.json').exists()and not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'predecessor_failed_or_wait_ended');time.sleep(5)
require(load(predecessor/'terminal.json')['execution']=='completed','predecessor_not_completed')
while pool.inspect()['reserved']['slots']:
 require(not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'reader_real_slot_wait_ended');time.sleep(5)
require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_local_bytes']and shutil.disk_usage(arc).free>=8*1024**3+q['maximum_archive_bytes'],'reader_disk_admission')
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_local_bytes']));al=None;stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
try:
 al=ap.reserve(q['job_id']+'-proof',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors,'reader_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<18000,'reader_time_or_cancel');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_local_bytes'],'reader_local_bound');require(shutil.disk_usage(arc).free>=8*1024**3,'archive_floor')
  with lock:pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 t=threading.Thread(target=watch,daemon=True);t.start()
 cat=arc/q['source_catalogue']['relative_path'];require(file_record(cat)['sha256']==q['source_catalogue']['sha256'],'source_catalogue_changed');receipt=load(cat);require(receipt['kind']=='timelearner_Classic_Rs_TauCquarter_actual24_primary'and receipt['expanded_bytes']==q['expected_expanded_bytes']and receipt['members']==q['expected_members']and receipt['original_confirmation_process_error_retained']and receipt['new_Test_completed_owned_process']and receipt['source_training_outcome']=='budget_exhausted'and not receipt['training_completed'],'source_scope_changed');packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(receipt['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',receipt['primary']);restored=O/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility='retain-regular-glog-aliases-v1');require(restoration['archive_members_verified']==receipt['members'],'full_primary_inventory_not_restored');write(O/'restoration.json',restoration);guard()
 dep=receipt['source_Train_catalogue'];p=arc/dep['relative_path'];require(file_record(p)['sha256']==dep['sha256'],'source_Train_dependency_changed');dc=load(p);resolve(dc['bundle'],arc);resolve(dc['primary'],arc);write(O/'original-Train-dependency.json',dict(catalogue=file_record(p),original_Train_not_reexpanded_or_independently_reaudited=True,training_completed=False));controls=[]
 for role,expected in q['control_commits'].items():
  bundle=restored/'control-Git'/(role+'-controls.bundle');target=O/(role+'-git');subprocess.run(['git','init','-q',str(target)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(target),'bundle','verify',str(bundle)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(target),'fetch','--no-tags','--no-recurse-submodules',str(bundle),expected],check=True,capture_output=True,timeout=60);head=subprocess.check_output(['git','-C',str(target),'rev-parse','FETCH_HEAD'],text=True,timeout=60).strip();require(head==expected,'private_control_commit_changed');controls.append(dict(role=role,commit=head,bundle=file_record(bundle)))
 write(O/'control-Git.json',dict(controls=controls));cases=[];native={}
 for expected in receipt['cases']:
  phase=expected['phase'];N=restored/expected['primary_prefix'];native[phase]=N;job=load(N/'job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(model,));counts=audit['metrics']['pooled_counts'];require(audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and all(counts[k]==expected['counts'][k]for k in ['TP','FP','FN','TN'])and counts==expected['counts']and model['model_revision']==expected['model_revision'],'recorded_primary_changed');require(audit_physical_model_data(model,frozen=True)['effective_threshold']==expected['threshold'],'actual_threshold_changed');write(O/(phase+'-production-audit.json'),audit);spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');write(O/(phase+'-timing.json'),summarize_trial_timing(spec,observations,audit['metrics']));cases.append(dict(phase=phase,counts=counts,model_revision=model['model_revision'],threshold=expected['threshold'],observations=8));del job,audit,spec,observations;gc.collect();guard()
 require(set(native)=={'baseline','recorded-confirmation','frozen-test'},'three_complete_phases_required');old=load(native['recorded-confirmation'].parent/'process/result.json');require(old['execution']=='process_error'and old['reason']=='phase_output_budget','original_process_error_changed');new=load(native['frozen-test'].parent/'run-manifest.json');require(new['execution']=='completed'and new['validity']=='valid','new_Test_status_changed');pairs=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   result=compare(load(native['recorded-confirmation']/('trial-'+str(i)+'.json')),load(native['frozen-test']/('trial-'+str(i)+'.json')));require(result['response_preserved'],'recorded_confirmation_Test_response_changed');pairs.append(dict(index=i,result=result))
 write(O/'eight-response-pairs.json',dict(pairs=pairs,all_8_responses_preserved=True));require(_source_snapshot(A,q['actor_commit'])==before,'reader_source_changed');report=dict(kind='timelearner_independent_Classic_Rs_Cquarter_24_primary_audit',schema_version=1,source_catalogue=file_record(cat),archive_members_verified=receipt['members'],phases=cases,private_control_Git_sets=len(controls),source_training_outcome='budget_exhausted',training_completed=False,all_8_confirmation_Test_responses_preserved=True,original_confirmation_execution='process_error',original_confirmation_reason='phase_output_budget',retained_original_runtime_execution_not_reattested=True,new_Test_completed_owned_process_retained=True,new_native_calls=0,new_Train=False,Same_Matrix=True,independent_holdout=False,scientific_verdict=None);write(O/'report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'proof-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'proof-bundle/bundle.json').stat().st_size+(O/'proof-bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_bytes'],'reader_proof_bound');guard();catalogue=dict(**report,bundle=store(O/'proof-bundle/bundle.json',arc),primary=store(O/'proof-bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes']);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),catalogue,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=catalogue,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if al:ap.release(al['token'],note='Independent archived 24-case proof publication ended.')
 pool.release(lease['token'],note='Independent archived 24-case reading ended; no Native execution.')
