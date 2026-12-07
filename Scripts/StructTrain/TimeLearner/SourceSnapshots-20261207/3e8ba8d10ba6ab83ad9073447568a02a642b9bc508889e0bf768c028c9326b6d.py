import sys,os
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/retained-M40-home-runtime-a1';cfg=dict(output=O)
w=r'''
from pathlib import Path
import sys,json,time,threading,traceback,os,stat,shutil,_thread
B=Path('/media/user/Data/TimeLearnerRefactor');S=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:lease=reg.reserve('Data4-M40-home-runtime-capsule-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(S),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=8*1024**3));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
stop=threading.Event()
def beat():
 while not stop.wait(10):
  reg.heartbeat(lease['token'],ttl_seconds=1200)
  if shutil.disk_usage(O).free<8*1024**3 or sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>8*1024**3:_thread.interrupt_main();return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);roots={p.name:str(p)for p in sorted(S.iterdir())if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(x in p.name.lower()for x in('axone','arbor'))};assert len(roots)==146
 modes={label+'/'+p.relative_to(Path(root)).as_posix():stat.S_IMODE(p.stat().st_mode)for label,root in roots.items()for p in Path(root).rglob('*')if p.is_file()}
 write_json_record(O/'source-file-modes.json',dict(kind='TimeLearner_runtime_file_modes',schema_version=1,modes=modes,original_source_roots=roots),output_root=O)
 r=create(roots,O/'payload',maximum_files=250000,maximum_bytes=128*1024**3,allow_internal_file_aliases=True)
 write_json_record(O/'result.json',dict(kind='TimeLearner_retained_runtime_capsule',host='17',roots=146,payload='payload/result.json',verification=r['verification'],source_files_deleted=0,source_namespace_unchanged=True),output_root=O);print(json.dumps(dict(completed=True,verification=r['verification'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Home M40 replay runtimes preserved on Data4; existing Data4 runtimes and original home files untouched')
''';x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-M40-home-runtime-preservation',memory=2*1024**3,wall=14400);save('tl-data4-M40-home-runtime-capsule-launch-20261207.json',x);print(json.dumps(x))
