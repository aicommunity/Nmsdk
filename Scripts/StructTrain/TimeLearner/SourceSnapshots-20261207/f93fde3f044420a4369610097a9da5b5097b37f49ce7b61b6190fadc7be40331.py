from pathlib import Path
import sys,os,json,hashlib,shutil,tarfile
b=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(b/'source-terminal-selection-sdk-a1'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
names=['build-terminal-selection-sdk-a1','build-large-state-transport-sdk-a2','build-large-state-transport-sdk-a1','build-shared-export-boundary-sdk-a2','build-fast-n1-current-sdk-a1','build-publication-receipt-sdk-a1','build-finalization-data-sdk-a1','build-august-phasea-de02-a1']
def quiet():
 for proc in Path('/proc').glob('[0-9]*'):
  if int(proc.name)==os.getpid():continue
  try:
   cwd=(proc/'cwd').resolve(strict=True);exe=(proc/'exe').resolve(strict=True)
   assert not (cwd.is_relative_to(b) or exe.is_relative_to(b)), 'owned_source_runtime_or_controller_still_active'
  except (OSError,ValueError):pass
quiet();registry=Reservations.open_existing(b/'resource-reservations.sqlite3');assert registry.inspect()['reserved']['slots']==0
paths=[]
for name in names:
 p=b/name;assert p.is_dir() and not p.is_symlink() and p.resolve(strict=True).parent==b.resolve(strict=True) and not (p/'.git').exists() and (p/'CMakeCache.txt').is_file()
 paths.append(p)
staging=b/'operations/retired-build-caches-20261119';assert not staging.exists();staging.mkdir(parents=True)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(staging/'operator.py').write_bytes(raw)
manifest={'kind':'timelearner_reproducible_build_cache_retirement','schema_version':1,'paths':[str(p) for p in paths],'source_repositories_deleted':False,'runtime_binaries_deleted':False,'scientific_primary_deleted':False,'cache_files':{},'scientific_verdict':None}
for p in paths:
 raw=(p/'CMakeCache.txt').read_bytes();target=staging/(p.name+'.CMakeCache.txt');target.write_bytes(raw);manifest['cache_files'][p.name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
(staging/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');archive=staging/'metadata.tar.gz'
with tarfile.open(archive,'w:gz') as tar:
 for p in [staging/'manifest.json',staging/'operator.py',*staging.glob('*.CMakeCache.txt')]:tar.add(p,arcname=p.name,recursive=False)
ar=Path('/mnt/nmsdk-structtrain-archive');ref=store(archive,ar);assert resolve(ref,ar).is_file()
lease=registry.reserve('maintenance-retire-old-build-caches-20261119',[dict(path=str(b),access='write')],ttl_seconds=120,demands=dict(slots=1,memory_bytes=1024**2,disk_bytes=1024**2))
before=shutil.disk_usage(b).free
try:
 quiet();registry.validate_paths(lease['token'])
 for p in paths:
  assert p.parent==b and p.resolve(strict=True).parent==b.resolve(strict=True) and not p.is_symlink()
  assert hashlib.sha256((p/'CMakeCache.txt').read_bytes()).hexdigest()==manifest['cache_files'][p.name]['sha256']
 for p in paths:shutil.rmtree(p)
finally:registry.release(lease['token'],note='Old generated CMake build caches retired; source, runtime and scientific primary retained')
record=dict(kind=manifest['kind'],schema_version=1,metadata=ref,deleted_paths=[str(p) for p in paths],free_before=before,free_after=shutil.disk_usage(b).free,scientific_primary_deleted=False,source_or_runtime_deleted=False,scientific_verdict=None)
(staging/'result.json').write_text(json.dumps(record,indent=2)+'\n');catalog=ar/'operations/timelearner/elder-build-cache-retirement-20261119.json';assert not catalog.exists();catalog.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record))
