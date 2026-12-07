from tl_data4_ops_20261206 import *
roots=['TLAgent-offload','NmsdkRuntime','from-11-offload-20261020','TLAgent-20261020','NmsdkStructTrainArchive','inh_grid_offload_20261023T1752Z','from-11-offload-inh_20261023T1752Z','Nmsdk-GitCodeCache','readback_ElderBin_20261031','RTlibs']
cfg=dict(roots=roots,output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/current-legacy-space-a1')
w=r'''
from pathlib import Path
import sys,json,time,subprocess,threading,traceback,os
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';D=Path('/media/user/Data');O=Path(cfg['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');paths=[D/n for n in cfg['roots']];assert all(p.is_dir()and not p.is_symlink()for p in paths)
lease=reg.reserve('Data4-current-legacy-space-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read')]+[dict(path=str(p),access='read')for p in paths],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);started=time.time();result={}
 for key,extra in [('physical_allocated_bytes',[]),('logical_bytes_including_hardlink_names',['--apparent-size','--count-links'])]:
  q=subprocess.run(['du','-x','-B1','-s',*extra,*map(str,paths)],capture_output=True,timeout=21600);(O/(key+'.txt')).write_bytes(q.stdout);(O/(key+'.stderr')).write_bytes(q.stderr);assert q.returncode==0,q.stderr[-3000:]
  result[key]={line.split('\t',1)[1]:int(line.split('\t',1)[0])for line in q.stdout.decode().splitlines()}
 result.update(started_unix=started,completed_unix=time.time(),snapshot_is_measurement_interval=True,other_live_directories_excluded=True,shared_inodes_counted_once_in_argument_order=True)
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(result),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Measured closed legacy trees; no source files changed')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-current-legacy-space',memory=512*1024**2,wall=24000);save('tl-data4-current-legacy-space-launch-20261206.json',x);print(json.dumps(x))
