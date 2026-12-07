from tl_data4_ops_20261206 import *
cfg=dict(source=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/M40-home-loose-files-and-aliases-a1',output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/publish-M40-home-loose-files-a1')
w=r'''
from pathlib import Path
import sys,json,hashlib,threading,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');S=Path(cfg['source']);O=Path(cfg['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
assert inspect(S/'contained')['all_processes_closed'] and(S/'result.json').is_file()and not(S/'failure.json').exists()
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('Data4-M40-home-loose-files-publication-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(S),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=3*1024**3))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 rows=[]
 for p in sorted(S.rglob('*')):
  if p.is_file()and p.relative_to(S).parts[0]not in('restored','sqlite-snapshots','tmp'):
   assert not p.is_symlink() and p.resolve()==p
   pre=p.stat();ref=archive.store(p,AR);post=p.stat();assert(pre.st_ino,pre.st_size,pre.st_mtime_ns)==(post.st_ino,post.st_size,post.st_mtime_ns)
   rows.append(dict(relative_path=p.relative_to(S).as_posix(),reference=ref))
 result=dict(kind='Data4_archive_local_closed_and_verified',source_host='17',source_root=str(S),source_objects=rows,all_destinations_verified=True,source_files_deleted=0)
 write_json_record(O/'result.json',result,output_root=O);ref=archive.store(O/'result.json',AR)
 write_json_record(O/'catalogue-reference.json',ref,output_root=O)
 print(json.dumps(dict(completed=True,objects=len(rows),catalogue=ref)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Closed M40 home package published without original deletion')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-local-M40-result-publication',memory=1024**3,wall=7200)
save('tl-data4-M40-home-loose-publication-launch-20261206.json',x);print(json.dumps(x))
