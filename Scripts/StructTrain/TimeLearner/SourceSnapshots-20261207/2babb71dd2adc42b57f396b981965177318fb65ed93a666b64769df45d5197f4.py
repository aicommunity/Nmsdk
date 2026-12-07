from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/current-working-tree-space-a1'
w=r'''
from pathlib import Path
import sys,json,time,subprocess,threading,traceback,os
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
mounts={line.split()[4].replace('\\040',' ')for line in Path('/proc/self/mountinfo').read_text().splitlines()};paths=[];excluded=[]
for p in sorted(B.iterdir()):
 if not p.is_dir()or p.is_symlink():continue
 if p.name=='maintenance'or str(p)in mounts or any(x in p.name.lower()for x in('axone','arbor')):
  excluded.append(str(p));continue
 paths.append(p)
assert paths
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+10800
while True:
 try:
  lease=reg.reserve('Data4-current-stable-working-tree-space-a1',[dict(path=str(O),access='write')]+[dict(path=str(p),access='read')for p in paths],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(10)
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);started=time.time();result={}
 for key,extra in [('physical_allocated_bytes',[]),('logical_bytes_including_hardlink_names',['--apparent-size','--count-links'])]:
  q=subprocess.run(['du','-x','-B1','-s',*extra,*map(str,paths)],capture_output=True,timeout=21600);(O/(key+'.txt')).write_bytes(q.stdout);(O/(key+'.stderr')).write_bytes(q.stderr);assert q.returncode==0,q.stderr[-3000:]
  result[key]={line.split('\t',1)[1]:int(line.split('\t',1)[0])for line in q.stdout.decode().splitlines()}
 result.update(started_unix=started,completed_unix=time.time(),snapshot_is_measurement_interval=True,excluded=excluded,maintenance_and_root_loose_files_require_final_separate_measurement=True,shared_inodes_counted_once_in_argument_order=True)
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(dict(completed=True,physical_bytes=sum(result['physical_allocated_bytes'].values()))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Measured stable source/runtime/result/cache directories without freezing publication controls or canonical archive')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-current-stable-working-tree-space',memory=512*1024**2,wall=36000);save('tl-data4-current-working-tree-space-launch-20261206.json',x);print(json.dumps(x))
