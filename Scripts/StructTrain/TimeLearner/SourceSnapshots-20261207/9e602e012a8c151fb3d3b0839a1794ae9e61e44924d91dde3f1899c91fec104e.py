from tl_data4_ops_20261206 import *
w=r'''
from pathlib import Path
import sys,json,time,threading,traceback,os,shutil,_thread
B=Path(CFG['base']);A=Path(CFG['actor']);O=Path(CFG['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;deadline=time.monotonic()+3600
while lease is None:
 try:lease=reg.reserve('Data4-retained-runtime-capsule-'+CFG['host'],[dict(path=str(O),access='write'),dict(path=str(B),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=CFG['budget']))
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
stop=threading.Event()
def beat():
 while not stop.wait(10):
  reg.heartbeat(lease['token'],ttl_seconds=1200)
  if shutil.disk_usage(O).free<CFG['floor']+64*1024**2 or sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>CFG['budget']:_thread.interrupt_main();return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 assert shutil.disk_usage(O).free>=CFG['floor']+CFG['budget'];os.nice(10)
 roots={p.name:str(p)for p in sorted(B.iterdir())if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(x in p.name.lower()for x in('axone','arbor'))};assert len(roots)==CFG['expected']
 for p in Path('/proc').glob('[0-9]*'):
  try:
   assert not(p.stat().st_uid==os.getuid()and(p/'comm').read_text().strip().startswith(('NeuroModeler','Test_PulseLib_'))),'native_runtime_owner_detected'
  except(FileNotFoundError,ProcessLookupError,PermissionError):pass
 write_json_record(O/'plan.json',dict(roots=roots,source_files_deleted=0,maximum_local_bytes=CFG['budget'],free_floor=CFG['floor']),output_root=O)
 result=create(roots,O/'payload',maximum_files=250000,maximum_bytes=256*1024**3,allow_internal_file_aliases=True,preserve_known_links=True,archive_root=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive'))
 write_json_record(O/'result.json',dict(kind='TimeLearner_retained_runtime_capsule',host=CFG['host'],roots=len(roots),payload='payload/result.json',verification=result['verification'],source_files_deleted=0,restoration_pending=True),output_root=O);print(json.dumps(dict(completed=True,roots=len(roots),verification=result['verification'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Retained replay binaries/resources preserved as an explicit capsule; original runtime files retained')
'''
(T/'tl_retained_runtime_capsule_worker_20261207.py').write_text(w,encoding='utf-8');compile(w,'runtime-worker','exec')
h=4;A=BASE[h]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=BASE[h]+'/maintenance/Data4Consolidation-20261207-a1/retained-runtime-capsule-a1';cfg=dict(base=BASE[h],actor=A,output=O,host=str(h),expected=3,budget=2*1024**3,floor=8*1024**3)
x=launch(h,A,O,'CFG='+repr(cfg)+'\n'+w,'Data4-retained-runtime-capsule',memory=2*1024**3,wall=14400);save('tl-data4-runtime-capsule-'+str(h)+'-launch-20261207.json',x);print(json.dumps(x))
