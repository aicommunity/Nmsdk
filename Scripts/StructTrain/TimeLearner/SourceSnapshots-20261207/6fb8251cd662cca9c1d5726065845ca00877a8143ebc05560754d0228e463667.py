from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);arc=Path(q['archive']);cache=Path(q['restored_cache']);R=cache/'restored';sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import require

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'closed_train_reader_worker_or_output_changed');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'closed_train_reader_archive');catalogue=arc/q['catalogue'];cr=file_record(catalogue);require(cr['sha256']==q['catalogue_sha256'],'closed_train_reader_catalogue_changed');cat=load(catalogue);require((cache/'packet/bundle.json').read_bytes()==resolve(cat['bundle'],arc).read_bytes(),'closed_train_reader_inventory_changed');bundle=load(cache/'packet/bundle.json');require(len(bundle['members'])==cat['members']==7135,'closed_train_reader_member_count');require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'closed_train_reader_disk_admission');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(cache,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();last=[0.];stop=threading.Event();errors=[];lock=threading.Lock()
def guard():
 require(not errors,'closed_train_reader_watchdog_failed');require(not(C/'cancel.request').exists(),'closed_train_reader_cancel');require(time.monotonic()-begun<18000,'closed_train_reader_wall_budget');require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'closed_train_reader_disk_floor');require(_allocated_output_bytes(O)<=q['maximum_output_bytes'],'closed_train_reader_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 actual={p.relative_to(R).as_posix()for p in R.rglob('*')if p.is_file()};require(actual==set(bundle['members']),'closed_train_reader_restored_namespace_changed')
 for index,(name,expected)in enumerate(bundle['members'].items()):
  p=R/name;rec=file_record(p);require(not p.is_symlink()and rec['size']==expected['bytes']and rec['sha256']==expected['sha256'],'closed_train_reader_restored_file_changed:'+name)
  if index%128==0:guard()
 N=R/'primary/Classic-Rs-Gen-2000Hz-train/native';job=load(N/'job.json');ex=load(N/'execution.json');require(ex['training_outcome']=='invalid_observation'and ex['model_revision']=='694c4a1824c6ad109e689fbfb713bc66f2ab7a853b357f9050a1e4d10de894c9','closed_train_reader_source_outcome_changed');(O/'progress.json').write_text(json.dumps(dict(phase='full-production-native-Train-data-audit',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));audit=audit_execution('train',N,job);require(audit['training_outcome']=='invalid_observation'and audit['completed_boundary']is False,'closed_train_reader_audit_outcome_changed');write(O/'training-audit.json',audit);del audit;gc.collect();guard();projection=project_file(N/'train_stopped_state.json',O/'actual-solo-DATA.json',expected_bytes=143606225,expected_sha256='dd6e96dfdd530d3f500704749bff7244c2a84155a0a124789bfa308cb6a588e5',maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2);require(projection['output']['sha256']=='ad60234a0149204b5d71174b8a4d8a8560c3cc53fe5e2a2d088d83b90702cc78'and projection['physical_model_data_sha256']=='765ebcd5cd88bcd99485d645150923e595c66149137696ef15cd76c179199a42','closed_train_reader_actual_DATA_changed');write(O/'projection.json',projection);guard()
 loaded=load(N.parent/'process/loaded-files.json')
 for rec in loaded:
  actual=file_record(R/'actual-loaded-files'/rec['sha256']/Path(rec['path']).name);require(actual['size']==rec['size']and actual['sha256']==rec['sha256'],'closed_train_reader_loaded_bytes_changed')
 G=O/'verified-control-Git';G.mkdir()
 def git(*args):return subprocess.check_output(['git','-C',str(G),*args],stderr=subprocess.STDOUT,timeout=90)
 git('init','-q');controls=[]
 for name,prefix in [('source','controls'),('archive','archive-declaration')]:
  git('bundle','verify',str(R/'control-Git'/(name+'-controls.bundle')));git('fetch','--no-recurse-submodules','--quiet',str(R/'control-Git'/(name+'-controls.bundle')),'HEAD');head=git('rev-parse','FETCH_HEAD').decode().strip();tracked=git('ls-tree','-r','--name-only',head).decode().splitlines();git('update-ref','refs/heads/verified-'+name,head)
  for rel in tracked:require((R/prefix/rel).read_bytes()==git('show',head+':'+rel),'closed_train_reader_control_bytes_changed')
  controls.append(dict(role=name,commit=head,tracked_bytes_verified=len(tracked)));guard()
 require(file_record(catalogue)==cr and _source_snapshot(A,q['actor_commit'])==before,'closed_train_reader_source_changed');report=dict(kind='timelearner_Classic_Gen_complete_primary_independent_training_reader',schema_version=1,source_catalogue=cr,archive_members_reverified=7135,expected_native_probes=192,expected_native_frames=691392,full_training_data_audit_passed=True,training_outcome='invalid_observation',completed_boundary=False,actual_model_epoch=12,model_revision=ex['model_revision'],physical_DATA=projection,all_actual_loaded_bytes_verified=True,control_Git=controls,original_native_owner_reobserved=False,native_execution_verified=False,source_archive_unchanged=True,new_native_model_calls=0,classification_not_repeated=True,scientific_verdict=None);write(O/'report.json',report)
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=cr,archive_members_reverified=7135,native_probes_reaudited=192,native_frames_reaudited=691392,training_outcome='invalid_observation',completed_boundary=False,actual_DATA_file_sha256=projection['output']['sha256'],all_actual_loaded_bytes_verified=True,control_Git_sets_verified=2,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-12-01'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);require(record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest(),'closed_train_reader_receipt_not_stable');guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Full canonical closed Train primary re-read; no Native execution or model/threshold change.')
