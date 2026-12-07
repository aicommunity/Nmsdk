from pathlib import Path
import os,sys,json,datetime,hashlib,subprocess,shutil,time,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);S=B/'readbacks'/q['source_job'];SC=B/'requests'/q['source_job'];O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
def tree(files,prefix,root):
 root=Path(root).resolve(strict=True)
 for directory,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(directory)/d).is_symlink()for d in dirs),'source_directory_alias')
  for name in sorted(names):
   if name=='.git':continue
   p=Path(directory)/name
   if p.is_symlink():require(p.parent.name=='EventsLog'and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and p.resolve(strict=True).parent==p.parent,'unexpected_source_file_alias')
   files[prefix+'/'+p.relative_to(root).as_posix()]=p
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_publication_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');begun=time.monotonic()
while not(S/'terminal.json').is_file():
 require(not(S/'failure.json').exists()and not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'source_failed_or_wait_ended');time.sleep(5)
require(load(S/'terminal.json')['execution']=='completed'and subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip()==q['source_control_commit'],'completed_original_source_required')
while pool.inspect()['reserved']['slots']:
 require(not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'publication_slot_wait_ended');time.sleep(5)
require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_local_bytes']and shutil.disk_usage(arc).free>=8*1024**3+q['maximum_archive_bytes'],'publication_disk_admission')
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(SC,'read'),(S,'read'),(O,'write'),(arc,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_local_bytes']));al=None;stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
try:
 al=ap.reserve(q['job_id']+'-primary',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors,'publication_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<18000,'publication_time_or_cancel');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_local_bytes'],'publication_local_bound');require(shutil.disk_usage(arc).free>=8*1024**3,'archive_floor')
  with lock:pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 t=threading.Thread(target=watch,daemon=True);t.start()
 dep=arc/q['source_Train_catalogue']['relative_path'];dr=file_record(dep);require(dr['sha256']==q['source_Train_catalogue']['sha256'],'original_timeout_catalogue_changed');dc=load(dep);resolve(dc['bundle'],arc);resolve(dc['primary'],arc);require(dc['original_execution']=='timeout'and dc['execution_document_missing']and dc['original_runtime_provenance']=='incomplete_loaded_files','original_Train_unknown_status_changed');write(O/'original-Train-dependency.json',dict(catalogue=dr,original_execution='timeout',training_outcome='unknown_after_external_timeout',source_history_audit_claimed=False,training_certificate_transferred=False,full_original_primary_not_recompressed=True))
 R=S/'recovered_actual_model';cases=[];source_groups=[]
 for phase in ['conversion','threshold']:
  root=B/'readbacks'/(q['source_job']+'-recovered_actual_model-'+phase);v=load(root/'terminal.json');require(v['physical_roundtrip_verified']and not v['training_certificate_transferred']and inspect(root/'process/contained')['all_processes_closed'],'actual_native_edit_not_closed');source_groups.append(root)
 for phase in ['baseline','confirmation','frozen-test']:
  root=R/phase;require(inspect(root/'process/contained')['all_processes_closed'],'source_group_live');proof=audit_run_manifest(root/'run-manifest.json');manifest=load(root/'run-manifest.json');require(proof['run_evidence_consistent']and manifest['execution']=='completed'and manifest['validity']=='valid'and manifest['analysis']['frozen_model_verified']and len(manifest['analysis']['metrics']['trials'])==8,'complete_frozen8_manifest_required');write(O/(phase+'-manifest-audit.json'),proof);spec,observations=load_physical_model_data_evaluation(root/'native/evaluation.json');timing=summarize_trial_timing(spec,observations,manifest['analysis']['metrics']);write(O/(phase+'-timing.json'),timing);model=load(root/'native/job.json')['source_model_data'];effective=audit_physical_model_data(model,frozen=True);nodes=model['neuron']['graph']['identity']['model']['nodes'];ltmem=[n['path']for n in nodes if'LTMembrane'in n['path'].split('.')];require(model['configuration']['model']['branch']and not ltmem,'declared_Branch_without_extra_LT_changed');cond=load(R/(phase+'-condition.json'));c=ConditionSpec.loads(json.dumps(cond['condition']));c.resolve({v['sha256']:v for v in cond['artifacts'].values()});require(c.fingerprint==cond['fingerprint']and cond['artifacts']['training_plan']['payload']['original_training_outcome']=='unknown_after_external_timeout','original_condition_scope_changed');cases.append(dict(phase=phase,counts=manifest['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],threshold=effective['effective_threshold'],condition_fingerprint=c.fingerprint,native_execution=file_record(root/'native/execution.json'),observations=8,additional_LTMembrane_paths=ltmem));source_groups.append(root);del manifest,spec,observations,model;gc.collect();guard()
 require(cases[1]['threshold']==cases[2]['threshold']and cases[1]['model_revision']==cases[2]['model_revision'],'fixed_threshold_or_model_changed');pairs=[]
 model=load(R/'frozen-test/native/job.json')['source_model_data']
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   a=load(R/'confirmation/native'/('trial-'+str(i)+'.json'));b=load(R/'frozen-test/native'/('trial-'+str(i)+'.json'));pairs.append(dict(index=i,result=compare(a,b)))
 del model;gc.collect()
 write(O/'eight-response-comparisons.json',dict(pairs=pairs,all_8_responses_preserved=all(v['result']['response_preserved']for v in pairs)));write(O/'cases.json',dict(cases=cases,original_Train_status='unknown_after_external_timeout',completed_training_not_claimed=True,Same_Matrix=True,independent_holdout=False,new_Train=False,training_certificate_transferred=False))
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'};tree(files,'source-recognition',S);tree(files,'source-controls',SC);tree(files,'analysis-source',A)
 for phase in ['conversion','threshold']:
  key=q['source_job']+'-recovered_actual_model-'+phase
  for prefix,root in [('edit-output',B/'readbacks'/key),('edit-inputs',B/'readbacks'/(key+'-inputs')),('edit-controls',B/'requests'/key)]:tree(files,prefix+'/'+phase,root)
 for root in source_groups:
  lp=root/'process/loaded-files.json'
  if lp.is_file():
   for rec in load(lp):
    actual=file_record(Path(rec['path']));require(all(actual[k]==rec[k]for k in ['size','sha256']),'captured_runtime_bytes_changed');files['captured-runtime/'+rec['sha256']+'/'+Path(rec['path']).name]=Path(rec['path'])
 for prefix,root in [('source',SC),('publication',C)]:
  bundle=O/(prefix+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=180);files['control-Git/'+bundle.name]=bundle
 for f in O.glob('*.json'):files['publication/'+f.name]=f
 require(sum(p.stat().st_size for p in files.values())<=q['maximum_expanded_bytes'],'publication_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_bytes'],'publication_compressed_bound');guard();require(_source_snapshot(A,q['actor_commit'])==before,'analysis_source_changed');receipt=dict(kind='timelearner_Branch_Rs_actual_stopped_DATA_recognition_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_job=q['source_job'],source_control_commit=q['source_control_commit'],original_Train_catalogue=q['source_Train_catalogue'],original_Train_execution='timeout',original_training_outcome='unknown_after_external_timeout',original_Train_runtime_provenance='incomplete_loaded_files',training_certificate_transferred=False,original_unknown_not_promoted=True,cases=cases,observations=24,new_Train=False,Same_Matrix=True,independent_holdout=False,all_new_native_groups_closed=True,all_8_confirmation_Test_responses_preserved=all(v['result']['response_preserved']for v in pairs),independent_reader_pending=True,visual_QA_pending=True,scientific_verdict=None);cat=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cat,receipt=receipt,new_Native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if al:ap.release(al['token'],note='Branch recognition publication ended; original timeout unknown retained.')
 pool.release(lease['token'],note='Branch recognition publication ended; no simulator executed.')
