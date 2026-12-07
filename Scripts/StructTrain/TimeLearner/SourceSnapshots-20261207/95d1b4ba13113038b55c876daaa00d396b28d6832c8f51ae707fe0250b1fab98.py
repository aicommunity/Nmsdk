from tl_data4_ops_20261206 import *
z=json.loads((T/'tl-Data4-batch-83db6c60-c035-4108-bcc7-ec6b92b86440-result.json').read_bytes())
cfg=dict(base=BASE[11],objects=z['result']['source_objects'],catalogue=z['catalogue'],source=BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/legacy-large-recording-a1',output=BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/retire-owned-large-archive-cache-a1')
w=r'''
from pathlib import Path
import json,sys
cfg=CONFIG;B=Path(cfg['base']);O=Path(cfg['output']);S=Path(cfg['source']);A=B/'operators/data4-storage-c87b40a877f0-20261206';AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert inspect(S/'contained')['all_processes_closed']
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Elder-retire-owned-verified-archive-cache-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(S),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
try:
 archive.resolve(cfg['catalogue'],AR)
 paths=[]
 for row in cfg['objects']:
  p=S/'payload'/row['relative_path'];assert p.resolve()==p and p.is_relative_to(S/'payload')and not p.is_symlink()
  ref=row['reference'];assert p.stat().st_size==ref['bytes']and archive._sha(p)==ref['sha256'];archive.resolve(ref,AR)
  paths.append((p,row))
 write_json_record(S/'Data4-package-reference.json',dict(kind='verified_owned_archive_cache_retirement',catalogue=cfg['catalogue'],package_files=cfg['objects'],actual_full_restore_verified_on_M40=True,original_historical_sources_deleted=False),output_root=S)
 reclaimed=0
 for p,row in paths:
  assert p.stat().st_size==row['reference']['bytes']
  write_json_record(p.with_name(p.name+'.archive.json'),row['reference'],output_root=S)
  reclaimed+=p.stat().st_blocks*512;p.unlink()
 write_json_record(O/'result.json',dict(only_owned_archive_cache_removed=True,allocated_bytes_reclaimed=reclaimed,original_historical_sources_deleted=False,catalogue=cfg['catalogue']),output_root=O)
finally:reg.release(lease['token'],note='Only our newly generated, centrally verified archive cache retired; original historical model tree untouched')
'''
x=launch(11,BASE[11]+'/operators/data4-storage-c87b40a877f0-20261206',cfg['output'],'CONFIG='+repr(cfg)+'\n'+w,'retire-confirmed-owned-archive-cache',memory=512*1024**2,wall=900);save('tl-Elder-own-package-cache-retirement-launch-20261206.json',x);print(json.dumps(x))
