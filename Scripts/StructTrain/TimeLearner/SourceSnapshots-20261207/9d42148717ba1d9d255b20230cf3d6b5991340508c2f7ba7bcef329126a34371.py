from tl_data4_ops_20261206 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('attempt',type=int);a=p.parse_args();label='elder-a'+str(a.attempt)
h=json.loads((T/('tl-data4-completed-host-11-'+label+'-published-batches-20261206.json')).read_bytes());assert h['complete']
objects=[r for b in h['batches']for r in b['result']['source_objects']if r['relative_path'].endswith('/bundle/primary.tar.xz')]
cfg=dict(source=h['source_root'],objects=objects,catalogues=[b['catalogue']for b in h['batches']],output=BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/retire-'+label+'-payloads-a1',job='Elder-retire-'+label+'-verified-payloads-20261206-a1')
w=r'''
from pathlib import Path
import json,sys
cfg=CONFIG;B=Path('/home/user/timelearner-refactor');S=Path(cfg['source']);O=Path(cfg['output']);A=B/'operators/data4-storage-3e06363af0c7-20261206';AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert inspect(S/'contained')['all_processes_closed']
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve(cfg['job'],[dict(path=str(O),access='write'),dict(path=str(S),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
try:
 for ref in cfg['catalogues']:archive.resolve(ref,AR)
 ready=[]
 for row in cfg['objects']:
  p=S/row['relative_path'];ref=row['reference'];assert p.resolve()==p and p.is_relative_to(S)and not p.is_symlink()
  before=p.stat();assert before.st_nlink==1 and before.st_size==ref['bytes']and archive._sha(p)==ref['sha256']
  archive.resolve(ref,AR);after=p.stat();assert(before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
  ready.append((p,row,after.st_ino,after.st_mtime_ns,after.st_blocks*512))
 write_json_record(S/'Data4-payload-retirement-map.json',dict(kind='verified_own_compressed_payload_retirement',catalogues=cfg['catalogues'],objects=cfg['objects'],original_experiment_sources_untouched=True),output_root=S)
 reclaimed=0
 for p,row,ino,mtime,blocks in ready:
  s=p.stat();assert(s.st_ino,s.st_mtime_ns,s.st_size)==(ino,mtime,row['reference']['bytes'])
  write_json_record(p.with_name(p.name+'.archive.json'),row['reference'],output_root=S);p.unlink();reclaimed+=blocks
 write_json_record(O/'result.json',dict(only_owned_compressed_caches_removed=True,files=len(ready),allocated_bytes_reclaimed=reclaimed,original_experiment_sources_untouched=True,catalogues=cfg['catalogues']),output_root=O)
finally:reg.release(lease['token'],note='Only verified generated compressed duplicates retired; source experiments and retained namespace metadata untouched')
'''
x=launch(11,BASE[11]+'/operators/data4-storage-3e06363af0c7-20261206',cfg['output'],'CONFIG='+repr(cfg)+'\n'+w,'Elder-retire-verified-owned-payloads',memory=512*1024**2,wall=900);save('tl-Elder-'+label+'-retirement-launch-20261206.json',x);print(json.dumps(x))
