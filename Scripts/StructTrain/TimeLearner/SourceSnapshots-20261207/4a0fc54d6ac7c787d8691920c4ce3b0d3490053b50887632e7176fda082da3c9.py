from tl_data4_ops_20261206 import *
h=json.loads((T/'tl-data4-completed-host-12-loose-a2-published-batches-20261206.json').read_bytes());assert h['complete']and len(h['batches'])==1
cfg=dict(host12=h['batches'][0]['catalogue'],output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/catalogue-support-file-sets-a1')
w=r'''
from pathlib import Path
import sys,json,time
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(cfg['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:
  lease=reg.reserve('Data4-explicit-support-file-sets-catalogue-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
try:
 ref17=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/publish-M40-home-loose-files-a1/catalogue-reference.json').read_bytes());entries=[]
 for host,ref in [('12',cfg['host12']),('17',ref17)]:
  pub=json.loads(archive.resolve(ref,AR).read_bytes());assert pub['all_destinations_verified'];objects={r['relative_path']:r['reference']for r in pub['source_objects']};paths=json.loads(archive.resolve(objects['original-paths.json'],AR).read_bytes());idx=json.loads(archive.resolve(objects['bundle/bundle.json'],AR).read_bytes());assert idx['archive_sha256']==objects['bundle/primary.tar.xz']['sha256']
  entries.append(dict(source_host=host,publication=ref,source_root=pub['source_root'],selected_files=len(paths['selected']),expanded_bytes=idx['expanded_bytes'],compressed_bytes=idx['archive_bytes'],package_files={n:objects[n]for n in('result.json','original-paths.json','bundle/bundle.json','bundle/primary.tar.xz')},restoration_verified=True,restore_reader='portable_primary.restore_native_bundle',source_files_deleted=0,live_registry_checkpoint=False))
 record=dict(kind='TimeLearner_Data4_explicit_file_sets_catalogue',schema_version=1,entries=entries,whole_source_roots_archived=False,source_files_deleted=0)
 write_json_record(O/'catalogue.json',record,output_root=O);ref=archive.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-06/support-file-sets-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert archive._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),selected_files=sum(e['selected_files']for e in entries)),output_root=O);print(json.dumps(dict(completed=True,catalogue=ref)),flush=True)
finally:reg.release(lease['token'],note='Explicit support metadata/file sets linked without claiming whole-tree or live checkpoint coverage')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-explicit-support-file-set-catalogue',memory=512*1024**2,wall=7200);save('tl-data4-support-file-set-catalogue-launch-20261206.json',x);print(json.dumps(x))
