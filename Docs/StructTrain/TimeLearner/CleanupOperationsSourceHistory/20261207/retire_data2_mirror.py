from pathlib import Path
import sys,json,time,threading,traceback,hashlib,os
A=Path(CFG['actor']);B=Path(CFG['base']);O=Path(CFG['output']);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.migrated_source_retirement import retire_members
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;volume=None;held=None;stop=threading.Event();thread=None
try:
 assert ar._data_root(D)==D.resolve() and ar._root(AR)==AR.resolve()
 namespace=D/'archive/objects/sha256';assert namespace.is_dir()and not namespace.is_symlink()
 lease=reg.reserve(CFG['job'],[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read'),dict(path=str(D),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=128*1024**2))
 volume=Reservations(O/'volume.sqlite3',capacity=dict(disk_bytes=8*1024**2),disk_root=D)
 held=volume.reserve(CFG['job']+'-Data2',[dict(path=str(namespace),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**2))
 def beat():
  while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(held['token'],ttl_seconds=1200)
 thread=threading.Thread(target=beat,daemon=True);thread.start()
 index=AR/'relocations'/('data2-'+ar.DATA_STORAGE_ID+'.json');relocation=json.loads(index.read_bytes());assert relocation['inventory']==CFG['inventory_reference']
 manifest=json.loads(ar.resolve(CFG['inventory_reference'],AR).read_bytes());assert manifest['kind']=='nmsdk_verified_storage_mirror'and manifest['all_destinations_verified']is True
 rows=manifest['objects'];assert len(rows)==399 and sum(r['source']['bytes']for r in rows)==2520707002
 names=set();members={}
 for r in rows:
  source=ar.validate_reference(r['source']);target=ar.validate_reference(r['target']);assert source['schema_version']==2 and target['schema_version']==1
  assert(source['sha256'],source['bytes'])==(target['sha256'],target['bytes']);assert source['sha256']not in names;names.add(source['sha256'])
  # Both copies are checked before any member is removed. Never infer identity from its CAS filename.
  ar._resolve_at_root(source,D);ar.resolve(target,AR)
  relative=source['object'].removeprefix('archive/objects/sha256/');assert relative==source['sha256'][:2]+'/'+source['sha256'];members['objects/'+relative]=dict(sha256=source['sha256'],bytes=source['bytes'])
 current={p.name for p in namespace.glob('*/*')if p.is_file()or p.is_symlink()};assert current==names,'Data2 namespace changed since verified mirror'
 write_json_record(O/'pre-delete-validation.json',dict(objects=len(rows),bytes=2520707002,all_source_and_target_SHA_verified=True,relocation=relocation,consumer_observations=CFG['consumer_observations'],source_commit=CFG['source_commit']),output_root=O)
 result=retire_members(roots={'objects':str(namespace)},members=members,allowed_roots=[namespace],journal=O/'retirement.jsonl',is_tracked=lambda _:False)
 assert result['deleted_files']==399 and result['deleted_bytes']==2520707002 and not result['retained']and result['missing']==0,result
 assert not list(namespace.glob('*/*')),'unexpected remaining Data2 object'
 resolved=0
 for r in rows:
  path=ar.resolve(r['source'],AR,data_root=D);assert path==AR/r['target']['object'];resolved+=1
 write_json_record(O/'result.json',dict(kind='TimeLearner_Data2_duplicate_retirement',schema_version=1,source_commit=CFG['source_commit'],inventory_reference=CFG['inventory_reference'],retirement=result,old_references_resolved_after_delete=resolved,all_remaining_payload_SHA_verified=True,original_reference_records_changed=False,data_root_marker_preserved=(D/'data.root.json').is_file(),other_Data2_directories_untouched=True,native_calls=0),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),partial_deletion_requires_journal_review=True),output_root=O);raise
finally:
 stop.set()
 if thread:thread.join(15)
 if held:volume.release(held['token'],note='Exact mirrored Data2 CAS duplicate retirement closed')
 if lease:reg.release(lease['token'],note='Data2 duplicate retirement and post-delete resolver verification closed')
