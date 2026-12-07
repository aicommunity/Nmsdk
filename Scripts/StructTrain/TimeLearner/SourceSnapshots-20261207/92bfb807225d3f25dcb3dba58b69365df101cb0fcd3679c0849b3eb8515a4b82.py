from pathlib import Path
import os,sys,json,time,traceback,subprocess,hashlib,threading,shutil,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-recognition-publication'/q['job_id']
assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record,_write_new_encoded_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
from Scripts.StructTrain.TimeLearner.contained_process import inspect
pools=[];leases=[];thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-begun<q['maximum_wall_seconds']and not(C/'cancel.request').exists(),'recognition_archive_cancel_wall_or_monitor')
 req(shutil.disk_usage(B).free>=q['minimum_metadata_free_bytes']and _allocated_output_bytes(O)<=32*1024**2,'recognition_archive_metadata_floor_or_output')
 req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=q['maximum_shared_bytes'],'recognition_archive_shared_floor_or_output')
 req(shutil.disk_usage(AR).free>=8*1024**3,'recognition_archive_index_floor')
 for pool,lease in zip(pools,leases):pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));import _thread;_thread.interrupt_main();return
def controls_files(root):
 files={}
 for base,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[n for n in dirs if n!='.git']
  req(not any((Path(base)/n).is_symlink()for n in dirs),'recognition_archive_control_directory_link')
  for name in names:
   path=Path(base)/name
   if name=='.git':continue
   req(not path.is_symlink()and path.is_file(),'recognition_archive_control_nonregular')
   files[path.relative_to(root).as_posix()]=path
 return files
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'recognition_archive_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit'])
 req(shutil.disk_usage(B).free>=q['minimum_metadata_free_bytes']+32*1024**2,'recognition_archive_metadata_admission')
 specs=[('resource-reservations.sqlite3',[(A,'read'),(C,'read'),(B/'requests','read'),(O,'write')]+[(B/'readbacks'/j,'read')for s in q['cases']for j in s['source_jobs']],dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2)),('resource-reservations-disk2tb.sqlite3',[(W,'write'),(D/'archive','write')],dict(disk_bytes=q['maximum_shared_bytes'])),('resource-reservations-archive-publication.sqlite3',[(AR,'write')],dict(disk_bytes=4*1024**2))]
 if q.get('archive_index_on_main_filesystem',False):
  req(AR.stat().st_dev==B.stat().st_dev,'recognition_archive_index_device_mismatch');specs[0][1].append((AR,'write'));specs.pop()
 from Scripts.StructTrain.TimeLearner.resource_reservations import coalesce_resource_requests
 for name,resources,demands in specs:
  pool=Reservations.open_existing(B/name);lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(path),access=access)for path,access in resources]),ttl_seconds=1200,demands=demands);pools.append(pool);leases.append(lease)
 write('reservations.json',dict(leases=leases));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard();results=[]
 for spec in q['cases']:
  case,j=spec['case_id'],spec['recognition_job'];R=B/'readbacks'/j;t=load(R/'terminal.json');req(t['execution']=='completed'and t['all_owned_Native_groups_closed'],'recognition_archive_source_not_closed');req(t['source_training_outcome']==spec['source_training_outcome'],'recognition_archive_source_outcome_changed');test=t['Test'];req(test['complete_observations']==8 and test['frozen_model_verified']and test['counts']==spec['Test_counts']and test['model_revision']==spec['recognition_model_revision'],'recognition_archive_actual_Test_differs')
  PC=W/case;PC.mkdir();proof=dict(case_id=case,actual_terminal=t,roots={},controls={},closed_native_groups=[],new_Native_calls=0);files={};root_checks=[];control_checks=[]
  rootnames=set()
  for source in spec['source_jobs']:
   for path in (B/'readbacks').iterdir():
    if path.is_dir()and(path.name==source or path.name.startswith(source+'-')):rootnames.add(path.name)
  req(j in rootnames,'recognition_archive_missing_main_root')
  for name in sorted(rootnames):
   root=B/'readbacks'/name;raw=snapshot(root.parent,[root.name]);regular={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in raw['regular'][root.name].items()};links=raw['links'][root.name];declarations=[dict(root=str(root),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()];verify_closed_namespace(root,declarations,links);label='recognition'if name==j else'auxiliary/'+name;proof['roots'][label]=dict(origin=str(root),files=regular,links=links);root_checks.append((root,declarations,links))
   for n in regular:files[label+'/'+n]=root/n
   for n in links:
    path=root/n;target=path.resolve(strict=True);req(path.name in ALIASES and target.is_relative_to(root)and target.is_file(),'recognition_archive_unsupported_link');files[label+'/'+n]=target
   for path in root.rglob('owned-unit.json'):
    actual=inspect(path.parent);req(actual['all_processes_closed'],'recognition_archive_Native_group_live');proof['closed_native_groups'].append(dict(directory=str(path.parent),observation=actual))
   guard()
  req(len(proof['closed_native_groups'])>=3,'recognition_archive_missing_Native_closure_bindings')
  for path in sorted((B/'requests').iterdir()):
   if not path.is_dir()or not any(path.name==n or path.name.startswith(n+'-')for n in spec['source_jobs']):continue
   head=subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','-C',str(path),'status','--porcelain','--untracked-files=all'],text=True);dest=PC/(path.name+'-controls.bundle');subprocess.run(['git','-C',str(path),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=120);subprocess.run(['git','-C',str(path),'bundle','verify',str(dest)],check=True,capture_output=True,timeout=120)
   inventory=controls_files(path);records={n:file_record(p)for n,p in inventory.items()};proof['controls'][path.name]=dict(commit=head,status=status,working_files=records,bundle=file_record(dest));files['control-Git/'+dest.name]=dest
   for n,p in inventory.items():files['working-controls/'+path.name+'/'+n]=p
   control_checks.append((path,head,status,records));guard()
  req(j in proof['controls'],'recognition_archive_missing_main_control_Git')
  source_request=load(B/'requests'/j/'request.json');runtime=Path(source_request['runtime']);files['controls/source-runtime.json']=runtime;files['controls/producer-worker.py']=C/'worker.py';files['controls/producer-request.json']=C/'request.json'
  write(case+'-origin-proof.json',proof);files['controls/origin-proof.json']=O/(case+'-origin-proof.json');req(sum(p.stat().st_size for p in files.values())<=1024**3,'recognition_archive_per_case_source_limit')
  bundle=create_native_bundle(files,PC/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();objects={n:store_data2(PC/'primary'/n,D)for n in('bundle.json','primary.tar.xz')}
  for ref in objects.values():resolve(ref,AR,data_root=D)
  for root,declarations,links in root_checks:verify_closed_namespace(root,declarations,links);guard()
  for path,head,status,records in control_checks:
   req(subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()==head and subprocess.check_output(['git','-C',str(path),'status','--porcelain','--untracked-files=all'],text=True)==status,'recognition_archive_control_Git_changed');now=controls_files(path);req(set(now)==set(records)and all(file_record(p)==records[n]for n,p in now.items()),'recognition_archive_control_bytes_changed')
  phase_prefixes={}
  for key in ['baseline']+(['confirmation']if t['confirmation']else[])+['Test']:
   native=Path(t[key]['run_manifest']['path']).parent/'native';matches=[label+'/'+native.relative_to(Path(row['origin'])).as_posix()for label,row in proof['roots'].items()if native.is_relative_to(Path(row['origin']))];req(len(matches)==1,'recognition_archive_phase_mapping');phase_prefixes[key]=matches[0]
  catalogue=dict(kind='timelearner_closed_Linux_recognition_complete_primary',schema_version=1,case_id=case,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],actual_terminal=t,phase_native_prefixes=phase_prefixes,source_Train_primary=spec.get('source_Train_primary'),source_Train_included=False,source_training_outcome=spec['source_training_outcome'],completed_boundary=False,source_regular_and_alias_namespace_checked_before_and_after=True,source_files_deleted=False,independent_restoration_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None)
  write(case+'-catalogue.json',catalogue);ref=store(O/(case+'-catalogue.json'),AR);named=AR/'experiments/2026-12-03'/(q.get('catalogue_prefix','Jump12')+'-'+case+'-complete-recognition-primary-20261203.json');named.parent.mkdir(parents=True,exist_ok=True);data=(O/(case+'-catalogue.json')).read_bytes();_write_new_encoded_json_record(named,data,output_root=AR);req(file_record(named)['sha256']==ref['sha256']and file_record(named)['size']==ref['bytes'],'recognition_archive_named_catalogue_changed')
  row=dict(case_id=case,catalogue=ref,named_catalogue=file_record(named),objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(PC/'primary/primary.tar.xz').stat().st_size,recognition_observations=16+(8 if t['confirmation']else 0),source_Train_included=False);results.append(row);write(case+'-complete.json',row);write('progress-'+case+'.json',dict(phase='case-published',completed_cases=len(results),total_cases=len(q['cases'])));guard();gc.collect()
 req(_source_snapshot(A,q['actor_commit'])==before,'recognition_archive_actor_changed');write('terminal.json',dict(execution='completed',validity='valid_complete_recognition_primary',cases=results,new_Native_calls=0,new_Train=False,source_files_deleted=False,independent_restoration_complete=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_retry=True,source_files_deleted=False));raise
finally:
 stop.set()
 if thread:thread.join(timeout=15)
 for pool,lease in reversed(list(zip(pools,leases))):pool.release(lease['token'],note='Closed recognition primary publication ended; original sources retained')
