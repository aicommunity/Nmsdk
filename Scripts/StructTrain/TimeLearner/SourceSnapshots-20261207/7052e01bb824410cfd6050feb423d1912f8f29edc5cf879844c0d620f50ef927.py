from pathlib import Path
import hashlib,json,os,runpy,shutil,sys,time,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1';c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
local=external=held_local=held_external=None
try:
 accepted=json.loads(Path('/home/user/timelearner-refactor/readbacks/Native-SDK-volume-tests-fr1327/terminal.json').read_bytes());assert accepted['testsRun']==59 and accepted['errors']==accepted['failures']==accepted['skipped']==0 and accepted['validity']=='valid'
 data=Path(q['data_root']);assert json.loads((data/'data.root.json').read_bytes())['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
 target=Path(q['packet_root']);assert not target.exists();assert target.parent.resolve()==data/'cache/timelearner'
 local=Reservations.open_existing(Path(q['execution_root'])/'resource-reservations.sqlite3');assert local.inspect()['reserved']['slots']==0
 held_local=local.reserve(q['job_id']+'-source-packet-preparation',[dict(path=str(p),access=a)for p,a in[(c,'read'),(Path(q['actor']),'read'),(Path(q['source_packet_directory']),'read')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['reserved_memory_bytes'],disk_bytes=16*1024**2))
 db=Path(q['volume_registry']);external=Reservations.open_existing(db)if db.exists()else Reservations(db,capacity={'disk_bytes':q['volume_capacity_bytes']},disk_root=data)
 assert external.schema=='4'and external.disk_root==data and external.capacity=={'disk_bytes':q['volume_capacity_bytes']}
 held_external=external.reserve(q['job_id']+'-source-packet-preparation',[dict(path=str(target),access='write')],ttl_seconds=600,demands={'disk_bytes':64*1024**2})
 assert shutil.disk_usage(data).free>=q['minimum_data_free_bytes']+64*1024**2
 declaration=json.loads((c/'source-declaration.json').read_bytes());expected={}
 for rows in declaration['variants'].values():
  for row in rows:
   record=row['projection']['pack'];name=record['path'];assert Path(name).name==name
   assert name not in expected or expected[name]==record;expected[name]=record
 assert sum(r['bytes']for r in expected.values())<=64*1024**2
 target.mkdir();proof={}
 for name,record in expected.items():
  source=Path(q['source_packet_directory'])/name;before=file_record(source);assert(before['size'],before['sha256'])==(record['bytes'],record['sha256'])
  with source.open('rb')as src,(target/name).open('xb')as dst:shutil.copyfileobj(src,dst,1024**2)
  previous=None;stable=0;transient=[]
  for attempt in range(12):
   try:after=file_record(target/name)
   except RuntimeError as error:
    assert str(error).startswith('file changed during provenance capture:'),str(error)
    transient.append(str(error));previous=None;stable=0;time.sleep(.5);continue
   assert(after['size'],after['sha256'])==(record['bytes'],record['sha256'])
   stable=stable+1 if after==previous else 1;previous=after
   if stable>=2:break
   time.sleep(.5)
  else:raise RuntimeError('new_owned_SMB_copy_never_stabilized:'+name)
  assert file_record(source)==before
  if transient:proof[name+'-SMB-first-read-diagnostics']=dict(observations=transient,stable_exact_reads=stable,original_hash_required=True)
  proof[name]=dict(bytes=after['size'],sha256=after['sha256'])
 with(target/'copy-proof.json').open('x')as f:json.dump(dict(source=q['source_packet_directory'],all_bytes_verified=True,packs=proof),f,indent=2)
 external.release(held_external['token'],note='All source-packet copies closed and exact bytes verified before read-only SDK build phase');held_external=None
 local.release(held_local['token'],note='Source-packet preparation closed; full SDK build acquires its own local and external-volume claims');held_local=None
except BaseException as error:
 print(json.dumps(dict(phase='packet_preparation',error=str(error),traceback=traceback.format_exc())),flush=True);raise
finally:
 if held_external is not None:external.release(held_external['token'],note='Packet preparation failed after synchronous copies closed; no compiler started')
 if held_local is not None:local.release(held_local['token'],note='Packet preparation failed after synchronous copies closed; no compiler started')
assert hashlib.sha256((c/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
sys.argv=[str(c/'worker.py'),'--controls',str(c)];runpy.run_path(str(c/'worker.py'),run_name='__main__')
