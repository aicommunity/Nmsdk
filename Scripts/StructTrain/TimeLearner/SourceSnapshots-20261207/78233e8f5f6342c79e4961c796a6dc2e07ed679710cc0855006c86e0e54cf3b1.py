from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/closed-host-archive-statistics-a2';cfg=dict(output=O)
w=r'''
from pathlib import Path
import sys,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:lease=reg.reserve('Data4-closed-host-archive-statistics-20261207-a2',[dict(path=str(O),access='write'),dict(path=str(AR),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
try:
 rows=[];unique={}
 for h,version in [('11','a1'),('17','a1'),('12','a1'),('4','a1'),('8','a1'),('14','a2')]:
  p=AR/'maintenance/2026-12-06'/('host-'+h+'-closed-result-pack-'+version+'.json');d=json.loads(p.read_bytes());u={}
  for c in d['cases']:
   r=c['package_files']['bundle/primary.tar.xz'];u[r['sha256']]=r['bytes'];unique[r['sha256']]=r['bytes']
  rows.append(dict(host=h,catalogue_relative=p.relative_to(AR).as_posix(),catalogue_ref=dict(sha256=ar._sha(p),bytes=p.stat().st_size),nonempty_trees=len(d['cases']),source_file_names=sum(c['files']for c in d['cases']),logical_expanded_bytes=sum(c['expanded_bytes']for c in d['cases']),summed_compressed_bytes=sum(c['package_files']['bundle/primary.tar.xz']['bytes']for c in d['cases']),unique_primary_objects=len(u),unique_primary_compressed_bytes=sum(u.values()),pending_cases=(len(d['pending_cases'])if 'pending_cases'in d else None),deferred=len(d['empty_or_deferred_roots']),empty_roots=sum(r.get('record',r).get('reason')=='tree_bundle_empty_sources'for r in d['empty_or_deferred_roots']),loose=len(d['pending_loose_entries'])))
 write_json_record(O/'result.json',dict(hosts=rows,total_trees=sum(r['nonempty_trees']for r in rows),total_logical_expanded_bytes=sum(r['logical_expanded_bytes']for r in rows),unique_primary_objects=len(unique),unique_primary_compressed_bytes=sum(unique.values()),logical_case_names_are_not_unique_scientific_experiments=True,source_files_deleted=0),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='Measured published metadata; physical allocation remains the independent global-du measurement')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-closed-host-archive-statistics',memory=512*1024**2,wall=7200);save('tl-data4-closed-host-archive-statistics-launch-20261207.json',x);print(json.dumps(x))
