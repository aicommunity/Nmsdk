from tl_data4_ops_20261206 import *
x=json.loads((T/'tl-local-metrics-cache-Data4-publication-progress-20261206.json').read_bytes());files={o['logical_name']:o['result']['reference']for o in x['objects']};assert set(files)=={'result.json','bundle/bundle.json','bundle/primary.tar.xz'}
cfg=dict(files=files,output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/catalogue-local-metrics-report-cache-a1')
w=r'''
from pathlib import Path
import sys,json,time
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(cfg['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import load_catalogue
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+3600
while True:
 try:
  lease=reg.reserve('Data4-local-metrics-report-cache-catalogue-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
try:
 files=cfg['files'];paths={n:archive.resolve(r,AR)for n,r in files.items()};source=json.loads(paths['result.json'].read_bytes());index=json.loads(paths['bundle/bundle.json'].read_bytes());assert(index['archive_sha256'],index['archive_bytes'])==(files['bundle/primary.tar.xz']['sha256'],files['bundle/primary.tar.xz']['bytes'])
 case=dict(case='local-metrics-report-cache',original_source_roots=source['source_roots'],package_files=files,expanded_bytes=source['source_expanded_bytes'],files=source['verification']['files'],restore_spec='result.json',scientific_verdict=None)
 catalogue=dict(kind='TimeLearner_Data4_host_results_catalogue',schema_version=1,source_host='local-Windows',cases=[case],source_files=files,all_published_payloads_verified=True,source_files_deleted=0,source_code_actor_at_capture='not_attested',scientific_verdict=None,complete_host_data_consolidation=False)
 write_json_record(O/'catalogue.json',catalogue,output_root=O);load_catalogue(O/'catalogue.json');ref=archive.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-06/local-metrics-report-cache-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert archive._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),files=case['files'],raw_bytes=case['expanded_bytes']),output_root=O);print(json.dumps(dict(completed=True,catalogue=ref)),flush=True)
finally:reg.release(lease['token'],note='Local report cache three complete objects indexed; no scientific verdict inferred')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-local-report-cache-catalogue',memory=1024**3,wall=7200);save('tl-data4-local-report-cache-catalogue-launch-20261206.json',x);print(json.dumps(x))
