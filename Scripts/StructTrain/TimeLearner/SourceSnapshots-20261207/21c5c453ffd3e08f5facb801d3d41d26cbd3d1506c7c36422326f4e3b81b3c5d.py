from tl_data4_ops_20261206 import *
lock=json.loads((T/'tl-data4-host14-last-metadata-20261207.json').read_bytes());O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/final-source-coverage-a1';cfg=dict(output=O,windows14=lock)
w=r'''
from pathlib import Path,PureWindowsPath
import json,sys,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import _source_path
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:lease=reg.reserve('Data4-final-source-coverage-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=16*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
def key(s):
 p=_source_path(s);return p.as_posix().casefold()if isinstance(p,PureWindowsPath)else p.as_posix()
try:
 support=json.loads((AR/'maintenance/2026-12-07/support-file-sets-a1.json').read_bytes());maps={}
 for e in support['entries']:
  assert e['restoration_verified'];maps[e['source_host']]=json.loads(ar.resolve(e['package_files']['original-paths.json'],AR).read_bytes())
 rows=[];missing=[]
 for h,version in [('11','a1'),('17','a1'),('12','a1'),('4','a1'),('8','a1'),('14','a2')]:
  cat=AR/'maintenance/2026-12-06'/('host-'+h+'-closed-result-pack-'+version+'.json');d=json.loads(cat.read_bytes());m=maps.get(h,{});selected=list(m.get('selected',{}).values());represented={key(r['original'])for r in selected};metadata={key(r['original'])for r in m.get('metadata_only',[])};links={key(r['original'])for r in m.get('filesystem_links',[])};loose=[];deferred=[]
  for row in d['pending_loose_entries']:
   value=row.get('record',row);path=value if isinstance(value,str)else value['path'];k=key(path)
   if k in represented:how='selected_file'
   elif k in metadata:how='declared_metadata_or_SQLite_auxiliary'
   elif k in links:how='explicit_link_record'
   elif h=='14'and k==key(CFG['windows14']['closed_job_lock']['path']):how='closed_lock_payload_in_this_record'
   else:how='MISSING';missing.append(dict(host=h,path=path))
   loose.append(dict(path=path,representation=how))
  for row in d['empty_or_deferred_roots']:
   v=row.get('record',row);reason=v['reason'];roots=v.get('roots',v.get('source_roots'));assert roots
   if reason=='tree_bundle_empty_sources':how='recorded_empty_tree'
   elif h=='14'and set(roots.values())=={r'C:\Projects\TimeLearnerWorker\bt-a3'}:how='retained_third_party_build_cache_outside_experiment_data'
   elif h in('11','17')and all(any(_source_path(r['original']).is_relative_to(_source_path(root))for r in selected)for root in roots.values()):how='explicit_support_tree_files_and_link_metadata'
   else:how='MISSING';missing.append(dict(host=h,deferred=v))
   deferred.append(dict(roots=roots,representation=how))
  rows.append(dict(host=h,catalogue_relative=cat.relative_to(AR).as_posix(),indexed_nonempty_trees=len(d['cases']),loose=loose,deferred=deferred,source_files_deleted=0))
 record=dict(kind='TimeLearner_Data4_result_source_coverage',schema_version=1,hosts=rows,missing=missing,result_data_coverage_complete=not missing,scope='Declared closed-result producer roots, their loose files, and explicit deferred fixtures; not every file of each computer',runtime_capsules_have_separate_acceptance=True,windows14_additional_metadata=CFG['windows14'],old_catalogues_rewritten=False)
 write_json_record(O/'result.json',record,output_root=O);assert not missing,('source_coverage_missing',len(missing));print(json.dumps(dict(completed=True,hosts=len(rows),missing=0)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='Every declared loose/deferred source has an explicit data, empty, compatibility or non-result classification')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-result-source-coverage',memory=512*1024**2,wall=7200);save('tl-data4-final-source-coverage-launch-20261207.json',x);print(json.dumps(x))
