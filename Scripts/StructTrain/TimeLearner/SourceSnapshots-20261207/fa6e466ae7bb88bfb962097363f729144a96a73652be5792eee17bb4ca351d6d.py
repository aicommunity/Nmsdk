from pathlib import Path
import sys,os,json,hashlib,subprocess,shutil,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=B/'readbacks'/q['source_job'];SC=B/'requests'/q['source_job'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
pool=volume=lease=vl=None
try:
 def write(n,v):
  with(O/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 assert shutil.disk_usage(B).free>=32*1024**3+128*1024**2
 data=Path(q['data_root']);assert shutil.disk_usage(data).free>=32*1024**3+128*1024**2
 before=_source_snapshot(A,q['actor_commit']);source=json.loads((S/'terminal.json').read_bytes());assert source['source_records_verified']==400 and source['git_metadata_unchanged']and not source['archived_scripts_materialized_or_executed']
 assert inspect(S/'process/contained')['all_processes_closed']
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(S,'read'),(SC,'read'),(O,'write')]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=128*1024**2));vl=volume.reserve(q['job_id'],[dict(path=str(data/'archive'),access='write')],ttl_seconds=1800,demands=dict(disk_bytes=128*1024**2));write('reservations.json',dict(main=lease,shared=vl))
 files={};originals={}
 def add(label,p):
  assert p.is_file()and not p.is_symlink()and label not in files
  files[label]=p;originals[str(p)]=file_record(p)
 for p in SC.iterdir():
  if p.is_file():add('controls/'+p.name,p)
 head=subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip();assert head==q['source_control_commit']
 pack=O/'control.bundle';subprocess.run(['git','-C',str(SC),'bundle','create',str(pack),'HEAD'],check=True,capture_output=True,timeout=60);add('control-git/control.bundle',pack)
 for p in S.rglob('*'):
  if p.is_file()and 'fixtures'not in p.relative_to(S).parts:add('readbacks/'+p.relative_to(S).as_posix(),p)
 assert sum(v['size']for v in originals.values())<=96*1024**2
 bundle=create_native_bundle(files,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);assert all(file_record(Path(p))==r for p,r in originals.items())
 refs={n:store_data2(O/'primary'/n,data)for n in('bundle.json','primary.tar.xz')}
 for r in refs.values():resolve(r,data_root=data)
 catalog=dict(kind='timelearner_migration400_production_cli_primary',schema_version=1,source_control_commit=head,source_terminal=source,objects=refs,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],included='All immutable request/control files and Git bundle; all readbacks and contained process outputs excluding regenerable fixtures/.git repositories. Exact fixture object packs and negative raw commit/tree are in controls.',historical_scripts_materialized_or_executed=False,new_model_execution=False,whole_migration_attested=False,auxiliary_git_loaded_map='unknown',scientific_verdict=None)
 write('catalogue.json',catalog);ref=store_data2(O/'catalogue.json',data);assert _source_snapshot(A,q['actor_commit'])==before
 write('terminal.json',dict(execution='completed',validity='published_objects_byte_verified',catalogue=ref,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],source_records_verified=400,whole_migration_attested=False,new_model_execution=False,scientific_verdict=None))
except BaseException as e:
 with(O/'failure.json').open('x',encoding='utf8')as f:json.dump(dict(reason=repr(e),traceback=traceback.format_exc()),f,indent=2)
 raise
finally:
 if vl is not None:volume.release(vl['token'],note='migration400 primary archive publication ended')
 if lease is not None:pool.release(lease['token'],note='metadata-only archive; no Native execution')
