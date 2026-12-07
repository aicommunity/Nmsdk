from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/final-global-physical-footprint-a1'
w=r'''
from pathlib import Path
import sys,json,time,subprocess,threading,traceback,os,shutil,_thread
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';D=B.parent;O=Path(CFG['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
names=['TLAgent-offload','NmsdkRuntime','from-11-offload-20261020','TLAgent-20261020','NmsdkStructTrainArchive','inh_grid_offload_20261023T1752Z','from-11-offload-inh_20261023T1752Z','Nmsdk-GitCodeCache','readback_ElderBin_20261031','RTlibs','TimeLearnerRefactor','Nmsdk-StructTrainExpArchive']
roots=[D/n for n in names];assert all(p.is_dir()and not p.is_symlink()for p in roots)
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');active=None;proc=None;stop=None;t=None;started=time.time();rows=[];os.nice(10)
def acquire(root):
 deadline=time.monotonic()+7200
 while True:
  try:return reg.reserve('Data4-final-global-physical-footprint-'+root.name,[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(root),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=8*1024**2))
  except ReservationError as e:
   if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
   time.sleep(5)
def fs():
 s=os.statvfs(D);return dict(total_bytes=s.f_blocks*s.f_frsize,allocated_bytes=(s.f_blocks-s.f_bfree)*s.f_frsize,free_including_reserved_bytes=s.f_bfree*s.f_frsize,available_user_bytes=s.f_bavail*s.f_frsize,reserved_free_bytes=(s.f_bfree-s.f_bavail)*s.f_frsize)
try:
 initial_fs=fs();errors=(O/'du.stderr').open('xb');mounts=[x.split()[4]for x in Path('/proc/self/mountinfo').read_text().splitlines()if x.split()[4].startswith(str(B)+'/')]
 for root in roots:
  active=acquire(root);stop=threading.Event()
  def beat():
   while not stop.wait(10):
    try:reg.heartbeat(active['token'],ttl_seconds=1200)
    except BaseException:_thread.interrupt_main();return
  t=threading.Thread(target=beat,daemon=True);t.start();row_start=time.time()
  if proc is None:proc=subprocess.Popen(['stdbuf','-o0','du','-x','-B1','-s','--null',*['--exclude='+m for m in mounts],'--files0-from=-'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors)
  proc.stdin.write(os.fsencode(root)+b'\0');proc.stdin.flush();record=bytearray()
  while True:
   b=proc.stdout.read(1)
   if not b:raise RuntimeError('du_ended_before_root:'+str(root))
   if b==b'\0':break
   record.extend(b);assert len(record)<32768
  size,path=bytes(record).split(b'\t',1);assert os.fsdecode(path)==str(root)
  rows.append(dict(path=str(root),allocated_bytes=int(size),started_unix=row_start,completed_unix=time.time()))
  p=O/'progress.pending';p.write_text(json.dumps(dict(completed=len(rows),total=len(roots),last=rows[-1],sum_allocated_bytes=sum(r['allocated_bytes']for r in rows))));p.replace(O/'progress.json')
  if root==roots[-1]:
   proc.stdin.close();assert proc.wait(timeout=60)==0;proc=None;errors.close();assert not(O/'du.stderr').read_bytes()
   write_json_record(O/'result.json',dict(kind='TimeLearner_Data4_final_physical_footprint',schema_version=1,roots=rows,total_research_allocated_bytes=sum(r['allocated_bytes']for r in rows),filesystem_before=initial_fs,filesystem_after=fs(),all_hardlinked_inodes_counted_once=True,hardlink_allocation_order=names,exclusions=mounts,not_a_single_instant_snapshot=True,started_unix=started,completed_unix=time.time(),du_version=subprocess.check_output(['du','--version']).decode().splitlines()[0],unrelated_top_names=[p.name for p in D.iterdir()if p.name not in names],source_files_deleted=0),output_root=O)
  stop.set();t.join(15);reg.release(active['token'],note='Completed one root in a single GNU du process retaining global inode deduplication');active=None
 print(json.dumps(dict(completed=True,physical_bytes=sum(r['allocated_bytes']for r in rows))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_modified=0),output_root=O);raise
finally:
 if proc is not None:proc.kill();proc.wait(timeout=60)
 if stop is not None:stop.set()
 if t is not None:t.join(15)
 if active is not None:reg.release(active['token'],note='Closed owned measurement process')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',O,'CFG='+repr(dict(output=O))+'\n'+w,'Data4-final-global-physical-footprint',memory=2*1024**3,wall=36000);save('tl-data4-final-global-physical-footprint-launch-20261207.json',x);print(json.dumps(x))
