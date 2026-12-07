from tl_data4_ops_20261206 import *
import uuid
nonce=str(uuid.uuid4());O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/delegated-Elder-runtime-a2';cfg=dict(output=O,nonce=nonce,maximum_bytes=4*1024**3)
w=r'''
from pathlib import Path
import sys,json,time,traceback,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import verify_stream
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');deadline=time.monotonic()+7200
while True:
 try:lease=reg.reserve('Data4-delegated-Elder-runtime-workspace-20261207-a2',[dict(path=str(O),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=12*1024**3));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
closed=False;error=None
try:
 assert shutil.disk_usage(O).free>=20*1024**3;W=O/'workspace';W.mkdir()
 while not(O/'foreign-writer-closure.json').is_file():
  reg.heartbeat(lease['token'],ttl_seconds=1200)
  record=dict(kind='TimeLearner_delegated_archive_workspace',schema_version=1,nonce=CFG['nonce'],source_host='11',workspace=str(W),maximum_bytes=CFG['maximum_bytes'],last_heartbeat_unix=time.time(),lease_token=lease['token'],maximum_expanded_bytes=256*1024**3,original_files_to_delete=0)
  p=O/'ready.pending';p.write_text(json.dumps(record));p.replace(O/'ready.json');time.sleep(5)
 proof=json.loads((O/'foreign-writer-closure.json').read_bytes());assert proof['nonce']==CFG['nonce']and proof['closure']['all_processes_closed'];closed=True
 assert proof['source_result_success'],proof
 verification=verify_stream(W/'payload/bundle/bundle.json');source=json.loads((W/'payload/result.json').read_bytes());assert len(source['source_roots'])==388 and source['source_namespace_unchanged']
 write_json_record(O/'result.json',dict(kind='TimeLearner_retained_runtime_capsule',host='11',roots=388,payload='workspace/payload/result.json',verification=verification,source_files_deleted=0,source_closure=proof,delegated_workspace_bytes_reserved=12*1024**3),output_root=O);print(json.dumps(dict(completed=True,verification=verification)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),foreign_writer_closed=closed,sources_deleted=0),output_root=O);raise
finally:
 if closed:reg.release(lease['token'],note='Observed source kernel closure and verified the centrally written replay capsule')
'''
compile(w,'parent','exec');(T/'tl_delegated_Elder_runtime_parent_worker_20261207.py').write_text(w,encoding='utf-8');save('tl-data4-delegated-Elder-runtime-config-20261207.json',cfg)
x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-delegated-Elder-runtime-workspace',memory=1024**3,wall=28800);save('tl-data4-delegated-Elder-runtime-parent-launch-20261207.json',x);print(json.dumps(x))
