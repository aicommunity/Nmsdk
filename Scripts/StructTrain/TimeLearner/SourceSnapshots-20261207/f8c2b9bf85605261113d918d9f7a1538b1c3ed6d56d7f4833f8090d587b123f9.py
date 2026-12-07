from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,time,traceback,stat,threading
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,DATA,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=DATA/'workspaces/closed-recognition-publication'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);log=(O/'collector.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
p=d=arc_pool=l=dl=al=None;started=time.monotonic();done=threading.Event();errors=[];thread=None
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def git(*a,raw=None):return subprocess.check_output(['git','-C',str(W/'input-controls'),*a],input=raw,stderr=subprocess.STDOUT)
def guard():
 req(not errors and time.monotonic()-started<7200 and not(C/'cancel.request').exists(),'closed_recognition_collect_cancel_or_wall');req(shutil.disk_usage(B).free>=1536*1024**2 and _allocated_output_bytes(O)<=32*1024**2,'closed_recognition_metadata_floor_or_bound');req(shutil.disk_usage(DATA).free>=32*1024**3 and _allocated_output_bytes(W)<=512*1024**2,'closed_recognition_shared_floor_or_bound')
 if l:p.heartbeat(l['token'],ttl_seconds=1200)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
 if al:arc_pool.heartbeat(al['token'],ttl_seconds=1200)
def watch():
 while not done.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return

def receiver_manifest(row):
 from pathlib import PurePosixPath
 from Scripts.StructTrain.TimeLearner.archive_retirement import _link
 R=Path(row['receiver']);regular=dict(row['files']);links={};policy=[]
 for name,origin in row['links'].items():
  relative=PurePosixPath(name);text=origin['link_text'];req(relative.name in ALIASES and PurePosixPath(text).name==text and text not in ('','.','..'),'closed_recognition_glog_alias_contract')
  target=(relative.parent/text).as_posix();req(target in row['files'],'closed_recognition_glog_target_not_in_origin_inventory');path=R/name
  if path.is_symlink():
   record=_link(path);req(record['link_text']==text,'closed_recognition_link_text_changed');links[name]=record;representation='actual_receiver_link'
  else:
   req(path.is_file(),'closed_recognition_alias_missing');actual=file_record(path);expected=row['files'][target];req(actual['size']==expected['bytes']and actual['sha256']==expected['sha256'],'closed_recognition_regular_glog_alias_bytes_differ');regular[name]=expected;representation='SMB_regular_alias_checked_against_original_target'
  policy.append(dict(alias=name,target=target,representation=representation,origin_link_record_preserved=True,original_files_changed=False))
 declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()]
 return R,declarations,links,policy

try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'closed_recognition_collector_changed');_data_root(DATA);before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(B).free>=1536*1024**2+32*1024**2,'closed_recognition_metadata_admission');req(shutil.disk_usage(AR).free>=8*1024**3+1024**2,'closed_recognition_small_archive_index_admission')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');arc_pool=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
 l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(AR,'write'),(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks'),'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(W),access='write'),dict(path=str(DATA/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3));al=arc_pool.reserve(q['job_id'],[dict(path=str(AR/'objects'),access='write'),dict(path=str(AR/'experiments/2026-12-03'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**2));write('reservations.json',dict(main=l,shared=dl,archive_index_volume=al));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 (W/'input-controls').mkdir();git('init','-q');raw=(C/'source-controls.pack').read_bytes();req(hashlib.sha256(raw).hexdigest()==q['source_pack_sha256'],'closed_recognition_input_Git_packet_changed');git('index-pack','--stdin',raw=raw);git('checkout','-qb','codex/declared-source-controls',q['source_control_commit']);proof=json.loads((W/'input-controls/origin-proof.json').read_bytes());req(proof['original_host']=='M40'and'MainPID=0\n'in proof['original_unit']and proof['actual_terminal']['execution']=='completed'and proof['actual_terminal']['all_owned_Native_groups_closed'],'closed_recognition_origin_not_closed')
 files={};readbacks=[];receiver_manifests=[];alias_policies=[]
 for label,row in proof['roots'].items():
  R=Path(row['receiver']);req(R==Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks')/Path(row['origin']).name,'closed_recognition_source_alias_mapping');R,declarations,receiver_links,policy=receiver_manifest(row);verify_closed_namespace(R,declarations,receiver_links);receiver_manifests.append((R,declarations,receiver_links));alias_policies.append(dict(label=label,aliases=policy));readbacks.append(dict(label=label,receiver=str(R),origin=row['origin'],regular_files=len(row['files']),links=len(row['links'])))
  for n in row['files']:files[label+'/'+n]=R/n
  for n,link in row['links'].items():
   path=R/n;target=path.resolve(strict=True);req(path.name in ALIASES and target.is_relative_to(R)and target.is_file(),'closed_recognition_unsupported_link');files[label+'/'+n]=target
  guard()
 for path in (W/'input-controls').iterdir():
  if path.is_file():files['controls/'+path.name]=path
 for n in ['worker.py','request.json']:files['producer/'+n]=C/n
 req(sum(p.stat().st_size for p in files.values())<=256*1024**2,'closed_recognition_total_source_bound');write('origin-readback.json',dict(roots=readbacks,original_groups_not_reinspected_on_this_other_host=True,origin_group_proof='controls/origin-proof.json'))
 write('alias-policy.json',dict(policy='retain-regular-glog-aliases-v1',roots=alias_policies,origin_link_provenance_not_reconstructed=True));files['producer/alias-policy.json']=O/'alias-policy.json'
 sourcecat=resolve(q['source_Train_primary'],AR,data_root=DATA);original=json.loads(sourcecat.read_bytes());req(original['members']==654 and original['training_outcome']=='invalid_observation'and not original['completed_boundary'],'closed_recognition_original_Train_archive_changed')
 for ref in original['objects'].values():resolve(ref,AR,data_root=DATA)
 bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();objects={n:store_data2(W/'primary'/n,DATA)for n in ['bundle.json','primary.tar.xz']}
 for ref in objects.values():resolve(ref,AR,data_root=DATA)
 for R,declarations,receiver_links in receiver_manifests:
  verify_closed_namespace(R,declarations,receiver_links);guard()
 catalogue=dict(kind='timelearner_closed_linux_recognition_composite_primary',schema_version=1,parts=dict(source_Train=dict(catalogue=q['source_Train_primary'],members=654,objects=original['objects']),recognition=dict(objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'])),source_cases=[dict(case_id='Classic-Ns-Gen-both',source_training_outcome='invalid_observation',completed_boundary=False,recognition=proof['actual_terminal'],recognition_member_prefix='recognition',baseline_directory='baseline/native',Test_directory='frozen-test/native')],original_source_controller_failure_preserved=True,actual_recognition_observations=16,source_runtime_auxiliary_role_unknowns_not_upgraded=True,source_files_deleted=False,new_Native_calls=0,independent_reader_complete=False,scientific_verdict=None)
 write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/'experiments/2026-12-03/M40-ClassicNs-Both-complete-recognition-primary-20261203.json';named.parent.mkdir(parents=True,exist_ok=True);data=(O/'catalogue.json').read_bytes()
 with named.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 req(named.read_bytes()==data,'closed_recognition_named_catalogue_changed');req(_source_snapshot(A,q['actor_commit'])==before,'closed_recognition_archive_actor_changed');guard();write('terminal.json',dict(execution='completed',validity='valid_closed_composite_primary',catalogue=ref,named_catalogue=file_record(named),parts=catalogue['parts'],members_new=len(bundle['members']),source_Train_members_reused=654,actual_recognition_observations=16,new_Native_calls=0,independent_reader_complete=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_retry=True,source_files_deleted=False));raise
finally:
 done.set()
 if thread:thread.join(timeout=15)
 if al:arc_pool.release(al['token'],note='Closed recognition archive index publication ended; at most1MiB')
 if dl:d.release(dl['token'],note='Closed recognition composite publication ended; original sources retained')
 if l:p.release(l['token'],note='Closed recognition publication ended; no Native calls')
