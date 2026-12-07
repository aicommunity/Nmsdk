from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/frozen-Git-pack-copies-a1'
w=r'''
from pathlib import Path
import sys,json,time,sqlite3,threading,traceback,os
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);R=Path('/media/user/Data/TLAgent-offload');DB=B/'maintenance/Data4Consolidation-20261206-a1/discovery-a2/payload/inventory.sqlite3';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.immutable_data_dedup import share_closed_group
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+21600
while True:
 try:
  lease=reg.reserve('Data4-frozen-Git-pack-physical-copies-a1',[dict(path=str(O),access='write'),dict(path=str(R),access='write'),dict(path=str(DB.parent),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(10)
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True);groups=[]
 for size in(290372285,244483563,243594986):
  names=[str(Path(p).relative_to('TLAgent-offload'))for(p,)in db.execute("select path from entries where kind='file'and size=?",(size,))if p.startswith('TLAgent-offload/')and '/objects/pack/'in p and p.endswith('.pack')]
  assert len(names)>=2;assert len({Path(p).name for p in names})==1
  # The helper deliberately retains two independent groups when the count exceeds64.
  for start in range(0,len(names),64):
   chunk=names[start:start+64]
   if len(chunk)>1:groups.append(chunk)
 db.close();opened=[];identities={}
 for names in groups:
  for n in names:
   p=R/n;st=p.lstat();assert st.st_nlink==1 and p.is_file()and not p.is_symlink();identities[(st.st_dev,st.st_ino)]=str(p)
 for proc in Path('/proc').glob('[0-9]*'):
  try:
   if proc.stat().st_uid!=os.getuid():continue
   for fd in(proc/'fd').iterdir():
    try:
     st=fd.stat()
     if(st.st_dev,st.st_ino)in identities:opened.append(dict(pid=proc.name,path=identities[(st.st_dev,st.st_ino)]))
    except(FileNotFoundError,PermissionError,ProcessLookupError):pass
  except(FileNotFoundError,PermissionError,ProcessLookupError):pass
 assert not opened,opened
 evidence=dict(kind='closed_October_offload_Git_pack_byte_copies',source_scope=str(R),observed_open_descriptors=opened,origin_refs_and_commit_history_unchanged=True,source_files_are_immutable_Git_pack_objects_not_loose_working_source=True)
 J=R/'_maintenance-Git-pack-dedup-20261206-a1';J.mkdir();write_json_record(O/'plan.json',dict(groups=groups,evidence=evidence),output_root=O);results=[]
 for i,names in enumerate(groups):
  z=share_closed_group(R,names,reg,lease['token'],J/(str(i)+'.jsonl'),closure_evidence=evidence);results.append(z);write_json_record(O/('group-'+str(i)+'-result.json'),z,output_root=O)
 result=dict(kind='Data4_exact_frozen_Git_pack_physical_dedup',groups_completed=results,allocated_bytes_reclaimed=sum(x['allocated_bytes_reclaimed']for x in results),all_original_names_preserved=True,all_pack_bytes_verified=True,Git_refs_and_history_changed=False,original_repositories_deleted=False)
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(dict(completed=True,groups=len(results),bytes_reclaimed=result['allocated_bytes_reclaimed'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Only full-SHA-identical frozen Git pack bytes shared; all paths, refs and commit identities retained')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-frozen-Git-pack-storage-dedup',memory=512*1024**2,wall=24000);save('tl-data4-frozen-Git-pack-dedup-launch-20261206.json',x);print(json.dumps(x))
