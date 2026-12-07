from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261207-a1/restore-Windows14-eight-observations-a1';cfg=dict(output=O)
w=r'''
from pathlib import Path
import sys,json,shutil,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=35*1024**3
lease=reg.reserve('Data4-real-Windows14-eight-observations-restoration-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 cat=AR/'maintenance/2026-12-06/host-14-closed-result-pack-a2.json';d=json.loads(cat.read_bytes());c=next(c for c in d['cases']if c['case']=='main/case-47');source=next(iter(c['original_source_roots'].values()));r=restore_source(cat,source,O/'full',archive_root=AR,case_id=c['case'],maximum_expanded_bytes=256*1024**2)
 assert r['restoration']['archive_members_verified']==45;native=Path(r['restored_path'])/'native';trials=[native/('trial-'+str(i)+'.json')for i in range(8)]
 assert all(p.is_file()and isinstance(json.loads(p.read_bytes()),dict)for p in trials);assert(native/'evaluation.json').is_file()and(native/'model.json').is_file()and(native/'model-after.json').is_file()
 write_json_record(O/'result.json',dict(kind='TimeLearner_real_Windows14_restoration',schema_version=1,restoration=r,files=45,trial_records=8,model_before_and_after_present=True,Data2_used=False,source_files_deleted=0,new_native_calculations=0,scientific_metrics_recomputed=False),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Full Classic baseline model and all eight actual observation records restored from Data4; no model execution repeated')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-real-Windows14-eight-observations-restoration',memory=1024**3,wall=3600);save('tl-data4-Windows14-eight-observations-restoration-launch-20261207.json',x);print(json.dumps(x))
