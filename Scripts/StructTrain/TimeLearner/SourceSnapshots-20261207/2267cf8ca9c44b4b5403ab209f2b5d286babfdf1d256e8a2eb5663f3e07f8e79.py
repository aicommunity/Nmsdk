from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,threading
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in('base','actor','data_root','archive_root')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-timelearner-primary'/q['job_id']
assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve,store
p=d=ap=l=dl=al=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'final_eval_primary_cancel_wall')
 req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'final_eval_metadata_floor_or_bound')
 req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=2*1024**3,'final_eval_shared_floor_or_bound')
 if l:p.heartbeat(l['token'],ttl_seconds=1200)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
 if al:ap.heartbeat(al['token'],ttl_seconds=1200)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'final_eval_worker_changed');_data_root(D)
 before=_source_snapshot(A,q['actor_commit']);roots={k:Path(v)for k,v in q['roots'].items()}
 for job in q['source_jobs']:
  state=subprocess.check_output(['systemctl','--user','show','tl-'+job+'.service','-p','MainPID'],text=True);req(state.strip()=='MainPID=0','final_eval_original_controller_live:'+job)
 terminal=json.loads((roots['confirmation-and-Test']/'terminal.json').read_bytes())
 req(terminal['execution']=='completed' and terminal['validity']=='valid_diagnostic_confirmation_and_frozen_Test' and terminal['complete_observations']==16 and terminal['source_Train_Native_execution']=='timeout' and terminal['source_Train_runtime_capture']=='incomplete_loaded_files' and not terminal['training_certificate_transferred'],'final_eval_scope_or_original_failure_changed')
 closures=[dict(path=v,state=inspect(Path(v)))for v in q['contained_groups']]
 req(len(closures)==5 and all(v['state']['all_processes_closed']for v in closures),'final_eval_all_five_groups_must_be_closed')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry']);ap=Reservations.open_existing(q['archive_registry'])
 l=p.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(O,'write'),*((v,'read')for v in roots.values()),(B/'requests','read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2))
 dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=4*1024**3))
 al=ap.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2))
 write('reservations.json',dict(main=l,data2=dl,archive=al));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 write('source-closure.json',dict(groups=closures,original_controller_terminal=terminal,new_Train=False,scientific_verdict=None))
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard();cases=[]
 for case in q['cases']:
  N=Path(case['native']);job=json.loads((N/'job.json').read_bytes());model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(model,));physical=audit_physical_model_data(model,frozen=True);metrics=audit['metrics'];spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,observations,metrics)
  req(audit['frozen_model_verified'] and metrics['validity']=='valid' and len(metrics['trials'])==8 and {k:metrics['pooled_counts'][k]for k in ('TP','FP','FN','TN')}==case['counts'] and physical['model_revision']==case['model_revision'] and physical['effective_threshold']==case['threshold'],'final_eval_production_case_changed:'+case['id'])
  write(case['id']+'-audit.json',audit);write(case['id']+'-timing.json',timing)
  cases.append(dict(id=case['id'],primary_prefix=case['primary_prefix'],model_revision=physical['model_revision'],threshold=physical['effective_threshold'],counts=metrics['pooled_counts'],timing=timing))
  del job,model,audit,spec,observations;import gc;gc.collect();guard()
 files={};checks=[]
 for label,root in roots.items():
  snap=snapshot(root.parent,[root.name]);regular={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in snap['regular'][root.name].items()};links=snap['links'][root.name];declarations=[dict(root=str(root),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()];verify_closed_namespace(root,declarations,links);checks.append((root,declarations,links))
  for name in regular:files[label+'/'+name]=root/name
  for name in links:
   target=(root/name).resolve(strict=True);req((root/name).name in ALIASES and target.is_relative_to(root)and target.is_file(),'final_eval_unsupported_alias');files[label+'/'+name]=target
  guard()
 control_commits={}
 for job in q['source_jobs']:
  SC=B/'requests'/job;head=subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip();dest=W/(job+'.bundle');subprocess.run(['git','-C',str(SC),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=60);files['Git-controls/'+job+'.bundle']=dest;control_commits[job]=head
  for folder,dirs,names in os.walk(SC):
   dirs[:]=[n for n in dirs if n!='.git']
   for name in names:
    path=Path(folder)/name;req(not path.is_symlink(),'final_eval_control_alias');files['controls/'+job+'/'+path.relative_to(SC).as_posix()]=path
 for name in ('request.json','worker.py','dependencies.json'):files['producer/'+name]=C/name
 files['producer/source-closure.json']=O/'source-closure.json'
 for case in cases:
  for suffix in ('-audit.json','-timing.json'):files['producer/'+case['id']+suffix]=O/(case['id']+suffix)
 expanded=sum(v.stat().st_size for v in files.values());req(expanded<=2*1024**3,'final_eval_source_byte_bound')
 body=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(W/'primary'/n,D)for n in ('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 for root,decl,links in checks:verify_closed_namespace(root,decl,links);guard()
 req(_source_snapshot(A,q['actor_commit'])==before,'final_eval_actor_changed')
 cat=dict(kind='timelearner_ClassicNsFast3_final_diagnostic24_primary',schema_version=1,objects=objects,members=len(body['members']),expanded_bytes=body['expanded_bytes'],cases=cases,control_commits=control_commits,source_dependencies=json.loads((C/'dependencies.json').read_bytes()),original_Train_execution='timeout',original_Train_runtime_provenance='incomplete_loaded_files',training_outcome='budget_exhausted',full_final_training_history_audit_complete=False,training_certificate_created=False,new_Native_calls=0,new_Train=False,independent_restoration_complete=False,scientific_verdict=None)
 write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True)
 with named.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 req(file_record(named)['sha256']==ref['sha256'],'final_eval_named_catalogue_changed');guard()
 write('terminal.json',dict(execution='completed',validity='complete_diagnostic24_primary',catalogue=ref,named_catalogue=file_record(named),members=len(body['members']),expanded_bytes=body['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,new_Native_calls=0,new_Train=False,original_failure_preserved=True,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
finally:
 stop.set()
 if thread:thread.join(timeout=12)
 if al:ap.release(al['token'],note='Diagnostic24 catalogue publication ended.')
 if dl:d.release(dl['token'],note='Diagnostic24 primary byte archive ended; originals retained.')
 if l:p.release(l['token'],note='Closed diagnostic evaluation publication; no Native/Train repeated.')
