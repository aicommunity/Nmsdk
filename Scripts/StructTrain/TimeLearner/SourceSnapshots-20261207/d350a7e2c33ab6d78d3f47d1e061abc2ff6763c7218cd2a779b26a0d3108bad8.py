from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/restore-local-metrics-report-cache-a1'
w=r'''
from pathlib import Path
import sys,os,json,shutil,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(OUTPUT);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=38*1024**3
lease=reg.reserve('Jump12-Data4-local-metrics-cache-full-restoration-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=6*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(AR);os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']='/nonexistent-data2-for-Data4-acceptance';cat=AR/'maintenance/2026-12-06/local-metrics-report-cache-a1.json';data=json.loads(cat.read_bytes());c=data['cases'][0];source=next(iter(c['original_source_roots'].values()))
 result=restore_source(cat,source,O/'full',archive_root=AR,case_id=c['case'],maximum_expanded_bytes=4*1024**3,maximum_package_bytes=2*1024**3)
 assert result['restoration']['archive_members_verified']==c['files']==163629
 write_json_record(O/'result.json',dict(restoration=result,all_original_members_verified=True,Data2_used=False,source_files_deleted=0,new_native_calculations=0,source_code_actor_at_capture='not_attested',scientific_verdict=None),output_root=O);print(json.dumps(dict(completed=True,files=c['files'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Full local report cache restored from Data4; original cache and all unique data retained')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-local-metrics-cache-full-restoration',memory=2*1024**3,wall=7200);save('tl-data4-local-metrics-cache-full-restore-launch-20261206.json',x);print(json.dumps(x))
