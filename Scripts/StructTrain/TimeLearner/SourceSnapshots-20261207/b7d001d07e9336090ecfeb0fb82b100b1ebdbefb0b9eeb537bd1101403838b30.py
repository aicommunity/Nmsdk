from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,_artifact_records
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'independent_reader_worker_or_output_changed');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'independent_reader_archive_marker');before=_source_snapshot(A,q['actor_commit']);S=B/'readbacks'/q['wait_for_closed_job'];begun=time.monotonic()
while True:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'independent_reader_wait_limit_or_cancel');require(not(S/'failure.json').exists(),'preceding_recognition_failed_no_retry')
 if(S/'terminal.json').is_file():
  require(load(S/'terminal.json')['execution']=='completed','preceding_recognition_not_completed');owner=load(S/'owner.json');stat=Path('/proc',str(owner['pid']),'stat')
  if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
 time.sleep(10)
require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'independent_reader_disk_admission');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_output_bytes']));ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');al=ap.reserve(q['job_id']+'-proof',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=64*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
 require(not errors,'independent_reader_watchdog_failed:'+repr(errors));require(time.monotonic()-started<18000 and not(C/'cancel.request').exists(),'independent_reader_time_or_cancel');require(shutil.disk_usage(B).free>=q['minimum_free_bytes']and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'independent_reader_disk_bound');require(shutil.disk_usage(arc).free>=q['minimum_free_bytes'],'independent_reader_archive_floor')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900);ap.heartbeat(al['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
 cat=arc/q['source_catalogue']['relative_path'];require(file_record(cat)['sha256']==q['source_catalogue']['sha256'],'source_catalogue_changed');receipt=load(cat);require(receipt['members']==1420 and receipt['expanded_bytes']==156594193 and receipt['source_Train_outcome']=='budget_exhausted'and receipt['independent_holdout']is False,'source_scope_changed');packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(receipt['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',receipt['primary']);restored=O/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored);require(restoration['archive_members_verified']==receipt['members'],'full_primary_inventory_not_restored');write(O/'restoration.json',restoration);guard()
 for name in ['source_Train_catalogue','independent_Train_reader_catalogue']:
  dep=q[name];p=arc/dep['relative_path'];require(file_record(p)['sha256']==dep['sha256'],'source_Train_dependency_changed:'+name);dc=load(p);resolve(dc['bundle'],arc);resolve(dc['primary'],arc)
  if name=='independent_Train_reader_catalogue':require(dc['full_primary_audit_passed']and dc['training_outcome']=='budget_exhausted'and dc['archive_members_verified']==7665,'source_Train_independent_audit_missing')
  write(O/(name+'.json'),dict(file=file_record(p),receipt=dc,existing_Train_primary_not_reexpanded=True))
 control_proofs=[]
 for role,expected in [('science','74f39a069acbbd935e422f35b36fa4f72070327a'),('archive','93455093a0cfdf06dc05da010f76a7b9c53ef077')]:
  bundle=restored/'control-Git'/(role+'-controls.bundle');target=O/(role+'-git');subprocess.run(['git','init','-q',str(target)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(target),'bundle','verify',str(bundle)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(target),'fetch','--no-tags','--no-recurse-submodules',str(bundle),expected],check=True,capture_output=True,timeout=60);head=subprocess.check_output(['git','-C',str(target),'rev-parse','FETCH_HEAD'],timeout=60).decode().strip();require(head==expected,'private_control_commit_changed');control_proofs.append(dict(role=role,commit=head,bundle=file_record(bundle)))
 write(O/'control-Git.json',dict(controls=control_proofs));models={};edits=[]
 for phase in ['conversion','threshold']:
  N=restored/phase/'native';ex=load(N/'execution.json');require(ex['sha256']==digest({k:v for k,v in ex.items()if k!='sha256'})and ex['execution']=='completed'and ex['physical_roundtrip_verified']and not ex['source_evidence_included']and not ex['training_certificate_transferred']and not ex['controller_checkpoint_created'],'physical_operation_evidence_changed');require(_artifact_records(N,ex)=={'model.json','input-projection.json'},'physical_operation_artifact_set');model=load(N/'model.json');audit=audit_physical_model_data(model,frozen=True);require(model['sha256']==ex['model_sha256']and model['source_boundary']==ex['source_boundary'],'physical_operation_model_binding');models[phase]=model;edits.append(dict(phase=phase,execution=file_record(N/'execution.json'),model_audit=audit,model_revision=model['model_revision'],retained_original_process_evidence_not_reattested=True));guard()
 write(O/'physical-operations-audit.json',dict(operations=edits));phase_results=[];model=None
 for phase in ['baseline','confirmation','frozen-test']:
  N=restored/phase/'native';job=load(N/'job.json');source=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(source,));expected=models['conversion'if phase=='baseline'else'threshold'];require(source==expected,'actual_evaluation_source_model_changed');require(audit['frozen_model_verified']and len(audit['metrics']['trials'])==8,'complete_frozen_observations_required');counts=audit['metrics']['pooled_counts'];expected_counts=dict(TP=0,FP=0,FN=1,TN=7)if phase=='baseline'else dict(TP=1,FP=6,FN=0,TN=1);require(all(counts[k]==v for k,v in expected_counts.items()),'actual_primary_counts_changed');write(O/(phase+'-production-audit.json'),audit);phase_results.append(dict(phase=phase,counts=counts,model_revision=source['model_revision'],observations=8));model=source;del job,source,audit;gc.collect();guard()
 pairs=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   p=compare(load(restored/'confirmation/native'/('trial-'+str(i)+'.json')),load(restored/'frozen-test/native'/('trial-'+str(i)+'.json')));require(p['response_preserved'],'confirmation_Test_waveform_changed');pairs.append(dict(trial=i,result=p))
 write(O/'eight-response-pairs.json',dict(pairs=pairs,all_8_responses_preserved=True));require(_source_snapshot(A,q['actor_commit'])==before,'independent_reader_actor_changed');report=dict(kind='timelearner_independent_Classic_Rs_COn_24_primary_audit',schema_version=1,source_catalogue=file_record(cat),archive_members_verified=receipt['members'],phases=phase_results,physical_operations_checked=2,private_control_Git_sets=2,source_training_outcome='budget_exhausted',training_completed=False,working_algorithm_criterion_met=False,all_8_confirmation_Test_responses_preserved=True,new_native_calls=0,new_Train=False,independent_holdout=False,retained_process_evidence_not_reattested=True,scientific_verdict=None);write(O/'report.json',report)
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'proof-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);catbody=dict(**report,bundle=store(O/'proof-bundle/bundle.json',arc),primary=store(O/'proof-bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes']);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),catbody,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=catbody,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Train=False,new_Native_calls=0));raise
finally:
 stop.set();t.join(15);pool.release(lease['token'],note='Independent archived evidence reading ended. No native model was executed.');ap.release(al['token'],note='Independent metadata proof publication ended; all sources retained.')
