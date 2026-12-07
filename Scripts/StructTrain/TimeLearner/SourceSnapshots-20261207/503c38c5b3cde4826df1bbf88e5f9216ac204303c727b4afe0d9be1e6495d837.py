from pathlib import Path,PureWindowsPath
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(B/'readbacks'/q['previous_reader'],'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>18000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_output_bytes']:raise RuntimeError('reader_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 restorations={};catalogues={}
 for role,item in q['catalogues'].items():
  p=arc/item['relative'];record=file_record(p);assert record['sha256']==item['sha256'];cat=load(p);catalogues[role]=dict(record=record,receipt=cat);previous=B/'readbacks'/q['previous_reader'];assert load(previous/'failure.json')['no_Native_retry'];owner=load(previous/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'];root=previous/('restored-'+role);metadata=load(resolve(cat['bundle'],arc));assert metadata==load(previous/('packet-'+role)/'bundle.json');seen=set()
  for folder,dirs,names in os.walk(root):
   assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for name in names:
    path=Path(folder)/name;rel=path.relative_to(root).as_posix();assert not path.is_symlink()and rel in metadata['members'];actual=file_record(path);expected=metadata['members'][rel];assert actual['size']==expected['bytes']and actual['sha256']==expected['sha256'];seen.add(rel)
  assert seen==set(metadata['members'])and len(seen)==cat['members'];proof=dict(kind='timelearner_reused_closed_restoration_fresh_all_byte_verification',archive_members_verified=len(seen),original_restoration=file_record(previous/('restoration-'+role+'.json')),restored_directory=str(root),all_member_bytes_reverified=True,no_Native_calls=True);restorations[role]=proof;write(O/('restoration-'+role+'.json'),proof);guard()
 R=B/'readbacks'/q['previous_reader']/'restored-primary';G=O/'verified-parent-control-Git';G.mkdir()
 def git(*args):return subprocess.check_output(['git','-C',str(G),*args],stderr=subprocess.STDOUT,timeout=90)
 git('init','-q');packet=R/'parent-control-Git.bundle';git('bundle','verify',str(packet));git('fetch','--no-recurse-submodules','--quiet',str(packet),'HEAD');head=git('rev-parse','FETCH_HEAD').decode().strip();assert head==q['parent_control_commit'];git('update-ref','refs/heads/verified',head);tracked=git('ls-tree','-r','--name-only',head).decode().splitlines()
 for name in tracked:assert (R/'parent-controls'/name).read_bytes()==git('show',head+':'+name)
 audits={}
 for phase in ['preflight','train']:
  N=R/'closed-case'/phase/'native';original=file_record(N/'execution.json');job=load(N/'job.json');(O/'progress.json').write_text(json.dumps(dict(phase='full-production-audit',operation=phase))+chr(10));audit=audit_execution(phase,N,job);assert file_record(N/'execution.json')==original;write(O/(phase+'-production-audit.json'),audit);audits[phase]={k:v for k,v in audit.items()if k in ['training_outcome','completed_boundary','native_execution_verified','training_certificate_verified']}
  if phase=='train':assert audit['training_outcome']=='budget_exhausted'and audit['completed_boundary']is False and audit['training_audit']['package_digest_verified']
  for rec in load(R/'closed-case'/phase/'process/loaded-files.json'):
   actual=file_record(R/'actual-loaded-files'/rec['sha256']/PureWindowsPath(rec['path']).name);assert actual['size']==rec['size']and actual['sha256']==rec['sha256']
  del audit,job;gc.collect();guard()
 assert _source_snapshot(A,q['actor_commit'])==before
 for item in catalogues.values():assert file_record(Path(item['record']['path']))==item['record']
 report=dict(kind='timelearner_Classic_Rs_round_robin_cold_independent_primary_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,parent_control_Git=dict(commit=head,tracked_bytes_verified=len(tracked)),audits=audits,full_primary_audit_passed=True,training_outcome='budget_exhausted',original_training_outcome_preserved=True,classification_not_performed=True,all_actual_loaded_bytes_verified=True,original_native_ownership_reattested=False,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report)
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogues={k:v['record']for k,v in catalogues.items()},archive_members_verified=sum(r['archive_members_verified']for r in restorations.values()),full_primary_audit_passed=True,training_outcome='budget_exhausted',classification_not_performed=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive/model response reader; no Native calls.')
