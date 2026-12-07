from tl_data4_ops_20261206 import *
x=json.loads((T/'tl-data4-latest12-20261207.json').read_bytes())['final-host-and-support-restoration-a3']['result.json'];proof=json.loads((T/'tl-data4-final-support-restoration-evidence-publication-20261207.json').read_bytes())['catalogue'];cfg=dict(sets=x['explicit_support_sets'],proof=proof,output=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/catalogue-complete-support-file-sets-a1')
w=r'''
from pathlib import Path
import sys,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:lease=reg.reserve('Data4-complete-support-file-sets-catalogue-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
try:
 old=json.loads((AR/'maintenance/2026-12-06/support-file-sets-a1.json').read_bytes());entries=list(old['entries']);archive.resolve(CFG['proof'],AR)
 for selected in CFG['sets']:
  archive.resolve(selected['publication'],AR);assert selected['all_original_members_verified']
  refs=selected['package_files']
  for n in('result.json','original-paths.json','bundle/bundle.json'):archive.resolve(refs[n],AR)
  idx=json.loads(archive.resolve(refs['bundle/bundle.json'],AR).read_bytes());assert idx['archive_sha256']==refs['bundle/primary.tar.xz']['sha256']
  entries.append(dict(source_host=selected['host'],publication=selected['publication'],selected_files=selected['files'],expanded_bytes=selected['expanded_bytes'],compressed_bytes=selected['compressed_bytes'],package_files=refs,restoration_verified=True,restore_reader='portable_primary.restore_native_bundle',source_files_deleted=0,live_registry_checkpoint=False,restoration_evidence_catalogue=CFG['proof']))
 assert len(entries)==4 and len({e['source_host']for e in entries})==4
 record=dict(kind='TimeLearner_Data4_explicit_file_sets_catalogue',schema_version=1,entries=entries,whole_source_roots_archived=False,source_files_deleted=0)
 write_json_record(O/'catalogue.json',record,output_root=O);ref=archive.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-07/support-file-sets-a1.json';target.parent.mkdir(exist_ok=True)
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert archive._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),selected_files=sum(e['selected_files']for e in entries),all_sets_restored=True),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='All four file sets fully restored; sources retained and original aliases recorded')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',cfg['output'],'CFG='+repr(cfg)+'\n'+w,'Data4-complete-support-file-set-catalogue',memory=512*1024**2,wall=7200);save('tl-data4-complete-support-index-launch-20261207.json',x);print(json.dumps(x))
