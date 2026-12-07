from pathlib import Path
import json,os,sys
c=Path(sys.argv[1]);s=json.loads((c/'specification.json').read_bytes());source=Path(s['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.closed_primary_bundle import collect
from Scripts.StructTrain.TimeLearner.portable_primary import ALIASES
out=Path(s['output']);native=Path(s['native']);root=native.parent.parent
assert inspect(out/'process/contained')['binding']['initial_main_pid']==os.getpid()
registry=Reservations.open_existing(Path(s['base'])/'resource-reservations.sqlite3')
lease=registry.reserve(s['job'],[dict(path=str(source),access='read'),dict(path=str(c),access='read'),dict(path=str(root),access='read'),dict(path=str(out),access='write')],ttl_seconds=7500,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=3*1024**3))
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(out/'reservation.json',lease)
files={};links={}
for p in sorted(root.rglob('*')):
 name=p.relative_to(root).as_posix()
 if p.is_symlink():
  assert p.name in ALIASES and p.is_file();links[name]=dict(link_text=os.readlink(p),link_not_followed=True)
 elif p.is_file():
  r=file_record(p);files[name]=dict(bytes=r['size'],sha256=r['sha256'])
 else:assert p.is_dir()
units=[]
for p in root.rglob('owned-unit.json'):
 r=inspect(p.parent);assert r['all_processes_closed'];units.append(dict(directory=str(p.parent),binding=r['binding']))
assert units and 'train/native/train_stopped_state.json'in files
manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=s['base'],roots=[dict(directory=str(root),prefix='science',files=files,links=links)],closed_units=units,bounds=dict(maximum_file_bytes=1024**3,maximum_total_bytes=4*1024**3,maximum_archive_bytes=2*1024**3),scientific_verdict=None)
write(out/'source-manifest.json',manifest)
def guard():
 assert not(out/'cancel.request').exists();registry.heartbeat(lease['token'],ttl_seconds=7500)
bundle=collect(manifest,out/'primary',guard,lambda n,v:write(out/n,v))
write(out/'analysis-result.json',dict(kind='timelearner_policy0_closed_complete_primary_archive',execution='completed',bundle={k:v for k,v in bundle.items()if k!='members'},source_files=len(files),source_links=len(links),source_bytes=sum(v['bytes']for v in files.values()),original_training_outcome='budget_exhausted',original_data_unchanged=True,independent_restore_pending=True,classification_performed=False,scientific_verdict=None))
