from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/frozen-Git-pack-inode-assessment-a1'
w=r'''
from pathlib import Path
import sys,json,time,sqlite3,threading,traceback,os
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);R=Path('/media/user/Data/TLAgent-offload');DB=B/'maintenance/Data4Consolidation-20261206-a1/discovery-a2/payload/inventory.sqlite3';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+7200
while True:
 try:
  lease=reg.reserve('Data4-frozen-Git-pack-inode-assessment-a1',[dict(path=str(O),access='write'),dict(path=str(R),access='read'),dict(path=str(DB.parent),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=256*1024**2,disk_bytes=8*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(10)
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True);groups={}
 for path,size in db.execute("select path,size from entries NOT INDEXED where kind='file'and size in(290372285,244483563,243594986)"):
  if not path.startswith('TLAgent-offload/')or '/objects/pack/'not in path or not path.endswith('.pack'):continue
  p=Path('/media/user/Data')/path;st=p.lstat();assert p.is_file()and not p.is_symlink();groups.setdefault(str(size),[]).append(dict(path=str(p),dev=str(st.st_dev),ino=str(st.st_ino),nlink=st.st_nlink,allocated_bytes=st.st_blocks*512))
 db.close();result=[]
 for size,files in groups.items():
  inodes={}
  for f in files:inodes.setdefault((f['dev'],f['ino']),f)
  result.append(dict(file_bytes=int(size),names=len(files),unique_inodes=len(inodes),allocated_bytes=sum(f['allocated_bytes']for f in inodes.values()),already_shared_names=len(files)-len(inodes),maximum_nlink=max(f['nlink']for f in files),files=files))
 write_json_record(O/'result.json',dict(groups=result,files_modified=0,bytes_reclaimed=0,previous_sharing_guard_refused_preexisting_links_before_any_mutation=True,Git_refs_and_history_changed=False),output_root=O);print(json.dumps([{k:v for k,v in g.items()if k!='files'}for g in result]),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),files_modified=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Read-only actual inode assessment; preexisting shared Git packs retained without mutation')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-frozen-Git-pack-inode-assessment',memory=256*1024**2,wall=18000);save('tl-data4-frozen-Git-pack-inode-assessment-launch-20261206.json',x);print(json.dumps(x))
