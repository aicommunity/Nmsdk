from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/restore-Elder-external-link-case-a1'
w=r'''
from pathlib import Path
import sys,os,json,time,shutil,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(OUTPUT);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
cat=AR/'maintenance/2026-12-06/host-11-closed-results-through-a4.json';deadline=time.monotonic()+1200
while not cat.is_file():
 assert time.monotonic()<deadline,'Elder_published_catalogue_not_ready';time.sleep(5)
data=json.loads(cat.read_bytes());candidates=[]
for c in data['cases']:
 refs=[x['reference']for x in c.get('structured_filesystem_links',{}).values()if x['kind']=='external_archive_object'];extra=sum(x['bytes']for x in refs)
 if refs and c['expanded_bytes']+extra<2*1024**3:candidates.append((extra,c))
assert candidates;extra,case=min(candidates,key=lambda x:x[0]);assert shutil.disk_usage(O).free>=36*1024**3
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Jump12-Data4-Elder-real-external-link-case-restoration-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=4*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(AR);os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']='/nonexistent-data2-for-Data4-acceptance';source=next(iter(case['original_source_roots'].values()))
 result=restore_source(cat,source,O/'full',archive_root=AR,case_id=case['case'],maximum_expanded_bytes=2*1024**3)
 assert result['restoration']['external_objects_materialized']>0 and result['restoration']['external_materialized_bytes']==extra
 write_json_record(O/'result.json',dict(restoration=result,all_external_bytes_verified=True,Data2_used=False,source_files_deleted=0,new_native_calculations=0,scientific_verdict=None),output_root=O);print(json.dumps(dict(completed=True,case=case['case'],external_bytes=extra)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Real repaired Elder CAS-linked primary restored from Data4 without Data2; original sources retained')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-Elder-real-CAS-linked-case-restoration',memory=1024**3,wall=3600);save('tl-data4-Elder-external-link-case-restoration-launch-20261206.json',x);print(json.dumps(x))
