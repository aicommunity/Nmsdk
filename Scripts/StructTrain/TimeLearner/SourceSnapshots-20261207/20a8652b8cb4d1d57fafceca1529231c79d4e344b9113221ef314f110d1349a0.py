from pathlib import Path,PurePosixPath
import sys,os,json,hashlib,shutil
b=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(b/'source-terminal-selection-sdk-a1'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
ar=Path('/mnt/nmsdk-structtrain-archive');name='s10-single-complete-sweep-branch-elder-a3'
catalog=ar/'experiments/2026-11-18/single-complete-sweep-branch/interrupted-export-primary-a2.json';record=json.loads(catalog.read_bytes())
assert record['primary']['sha256']=='ccfc316d1da3d9ee84f66092e02c674153891c0aaef7a6ff44d9ca9cc711ec85' and record['members']==2886
resolve(record['primary'],ar);manifest=json.loads(resolve(record['bundle_manifest'],ar).read_bytes())
assert manifest['archive_sha256']==record['primary']['sha256'] and len(manifest['members'])==2886
def quiet():
 for proc in Path('/proc').glob('[0-9]*'):
  if int(proc.name)==os.getpid():continue
  try:
   assert not ((proc/'cwd').resolve(strict=True).is_relative_to(b) or (proc/'exe').resolve(strict=True).is_relative_to(b)), 'owned_worker_is_active'
  except (OSError,ValueError):pass
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for raw in iter(lambda:f.read(1024**2),b''):h.update(raw)
 return h.hexdigest()
quiet();registry=Reservations.open_existing(b/'resource-reservations.sqlite3');assert registry.inspect()['reserved']['slots']==0
staging=b/'operations/retired-archived-raw-20261119';assert not staging.exists();staging.mkdir(parents=True)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(staging/'operator.py').write_bytes(raw)
lease=registry.reserve('maintenance-retire-archived-raw-20261119',[dict(path=str(b),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**2,disk_bytes=1024**2))
selected=[];missing=[];before=shutil.disk_usage(b).free
try:
 for member,expected in manifest['members'].items():
  parts=PurePosixPath(member).parts
  if parts[:3]!=(name,'branch','native'):continue
  assert len(parts)>=4 and '..' not in parts and not PurePosixPath(member).is_absolute()
  if PurePosixPath(member).suffix not in ('.json','.csv'):continue
  if parts[-1] in ('execution.json','training_summary.json','train_stopped_summary.json','initial-state.json','job.json'):continue
  p=b/'readbacks'/Path(*parts)
  if not p.exists():missing.append(member);continue
  assert p.is_file() and not p.is_symlink() and p.resolve(strict=True).is_relative_to(b/'readbacks'/name/'branch/native')
  st=p.stat();assert st.st_size==expected['bytes'] and sha(p)==expected['sha256']
  selected.append((member,p,(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns),expected))
 assert selected and any(p.name=='train_stopped_state.json' for _,p,_,_ in selected)
 plan=dict(kind='timelearner_verified_archived_raw_duplicate_retirement',schema_version=1,job=name,primary=record['primary'],manifest=record['bundle_manifest'],
  selected={m:e for m,_,_,e in selected},missing=missing,unique_primary_deleted=False,source_or_runtime_deleted=False,scientific_verdict=None)
 (staging/'verified-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 # Persist the proof before removing the independently hash-verified duplicates.
 plan_ref=store(staging/'verified-plan.json',ar);resolve(plan_ref,ar)
 quiet();registry.validate_paths(lease['token'])
 for _,p,identity,_ in selected:
  st=p.stat();assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==identity
 for _,p,_,_ in selected:p.unlink()
 result=dict(kind=plan['kind'],schema_version=1,job=name,plan=plan_ref,original_primary=record['primary'],deleted_files=len(selected),deleted_logical_bytes=sum(e['bytes'] for _,_,_,e in selected),free_before=before,free_after=shutil.disk_usage(b).free,
  metadata_and_inputs_retained=True,unique_primary_deleted=False,source_or_runtime_deleted=False,scientific_verdict=None)
 (staging/'result.json').write_text(json.dumps(result,indent=2)+'\n')
 out=ar/'operations/timelearner/elder-archived-raw-retirement-20261119.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result))
finally:registry.release(lease['token'],note='Only exact raw/model duplicates of verified central archive retired; source, runtime and metadata retained')
