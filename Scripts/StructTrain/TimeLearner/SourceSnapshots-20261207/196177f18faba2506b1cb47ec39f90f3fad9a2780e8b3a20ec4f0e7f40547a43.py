from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/current-working-tree-space-a3'
w=r'''
from pathlib import Path
import sys,json,time,subprocess,threading,traceback,os,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');mounts={x.split()[4]for x in Path('/proc/self/mountinfo').read_text().splitlines()};paths=[p for p in sorted(B.iterdir())if p.is_dir()and not p.is_symlink()and p.name!='maintenance'and str(p)not in mounts and not any(x in p.name.lower()for x in('axone','arbor'))];assert paths
assert shutil.which('du')and shutil.which('stdbuf')

def acquire(name,root=None):
 resources=[dict(path=str(O),access='write'),dict(path=str(A),access='read')]+([dict(path=str(root),access='read')]if root is not None else[]);deadline=time.monotonic()+10800
 while True:
  try:return reg.reserve(name,resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=8*1024**2))
  except ReservationError as e:
   if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
   time.sleep(5)

started=time.time();result={};os.nice(10);active=None;proc=None;stop=None;thread=None
try:
 for phase,extra in [('physical_allocated_bytes',[]),('logical_bytes_including_hardlink_names',['--apparent-size','--count-links'])]:
  rows={};log=O/(phase+'.stderr');errors=log.open('xb');proc=None
  for i,root in enumerate(paths):
   active=acquire('Data4-working-space-a3-'+phase[:8]+'-'+str(i),root);stop=threading.Event()
   def beat():
    while not stop.wait(10):reg.heartbeat(active['token'],ttl_seconds=1200)
   thread=threading.Thread(target=beat,daemon=True);thread.start()
   if proc is None:proc=subprocess.Popen(['stdbuf','-o0','du','-x','-B1','-s','--null',*extra,'--files0-from=-'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors)
   proc.stdin.write(os.fsencode(root)+b'\0');proc.stdin.flush();row=bytearray()
   while True:
    c=proc.stdout.read(1)
    if not c:raise RuntimeError('du_ended_before_root_record:'+str(root))
    if c==b'\0':break
    row.extend(c);assert len(row)<32768
   value,path=bytes(row).split(b'\t',1);assert os.fsdecode(path)==str(root);rows[str(root)]=int(value)
   progress=O/'progress.pending';progress.write_text(json.dumps(dict(phase=phase,completed_roots=i+1,total_roots=len(paths),current_root=str(root))));progress.replace(O/'progress.json')
   if i==len(paths)-1:
    proc.stdin.close();assert proc.wait(timeout=60)==0,'du_failed';errors.close();assert not log.read_bytes(),log.read_text()[-2000:];proc=None
    write_json_record(O/(phase+'.json'),rows,output_root=O)
   stop.set();thread.join(15);reg.release(active['token'],note='GNU du emitted the completed root record; no next input path supplied until next positive lease');active=None
  result[phase]=rows
 active=acquire('Data4-working-space-a3-final-record');result.update(started_unix=started,completed_unix=time.time(),snapshot_is_measurement_interval=True,maintenance_and_root_loose_files_require_final_separate_measurement=True,shared_inodes_counted_once_in_one_du_process_per_phase=True,resource_scope_per_root=True,du_version=subprocess.check_output(['du','--version']).decode().splitlines()[0])
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(dict(completed=True,physical_bytes=sum(result['physical_allocated_bytes'].values()))),flush=True)
except BaseException as e:
 if active is not None:write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_modified=0),output_root=O)
 raise
finally:
 if proc is not None:
  proc.kill();proc.wait(timeout=60)
 if stop is not None:stop.set()
 if thread is not None:thread.join(15)
 if active is not None:reg.release(active['token'],note='Footprint task closed its owned du process before release')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-sequential-scoped-working-tree-footprint',memory=2*1024**3,wall=36000);save('tl-data4-current-working-tree-space-a3-launch-20261206.json',x);print(json.dumps(x))
