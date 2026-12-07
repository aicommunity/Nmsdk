from pathlib import Path
import os,sys,json,stat,hashlib,tarfile,shutil,time,traceback
sys.dont_write_bytecode=True;actor=Path('/home/user/timelearner-refactor/source-Linux-cadence32-elder-ep11');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.external_archive import store
base=Path('/home/user/timelearner-refactor').resolve(strict=True);target=base/'readbacks/s10-runtime-relocation-a1/source-a2';nas=Path('/mnt/nmsdk-structtrain-archive');out=nas/'operations/maintenance/Elder-relocation-source-cache-fr95';out.mkdir(parents=True);log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def digest(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest')else hash_stream(f)
def hash_stream(stream):
 h=hashlib.sha256()
 for chunk in iter(lambda:stream.read(1024**2),b''):h.update(chunk)
 return h.hexdigest()
def inspect_source(hash_bytes):
 rows={}
 for folder,dirs,names in os.walk(target,followlinks=False):
  for n in list(dirs):
   p=Path(folder)/n
   if p.is_symlink():rows[p.relative_to(target).as_posix()]=dict(kind='symlink',target=os.readlink(p));dirs.remove(n)
  for n in names:
   p=Path(folder)/n;relative=p.relative_to(target).as_posix();s=p.lstat()
   if stat.S_ISLNK(s.st_mode):rows[relative]=dict(kind='symlink',target=os.readlink(p));continue
   assert stat.S_ISREG(s.st_mode)and p.resolve().is_relative_to(target)
   rows[relative]=dict(kind='file',bytes=s.st_size,mtime_ns=s.st_mtime_ns,inode=s.st_ino,mode=stat.S_IMODE(s.st_mode),**({'sha256':digest(p)}if hash_bytes else{}))
 return rows
def unused():
 assert target.resolve(strict=True)==target and target.parent==base/'readbacks/s10-runtime-relocation-a1'and target.name=='source-a2'and(target/'.git').is_dir()
 for folder in Path('/proc').iterdir():
  if not folder.name.isdigit():continue
  try:
   if folder.stat().st_uid!=os.getuid():continue
   command=(folder/'cmdline').read_bytes();assert str(target).encode()not in command,'cache_referenced_in_live_command'
   relevant=any(word in command.lower()for word in [b'python',b'timelearner',b'nmsdk',b'neuromodeler',b'cmake',b'ninja',b'g++',b'gcc',b'git'])
   for name in ['cwd','exe']:
    try:assert not Path(os.readlink(folder/name)).is_relative_to(target)
    except FileNotFoundError:pass
    except PermissionError:
     if relevant:raise
   if relevant:assert str(target).encode()not in(folder/'maps').read_bytes(),'cache_referenced_by_project_process'
  except (FileNotFoundError,ProcessLookupError):pass
 active=base/'requests/classic-q3-cadence32-elder-ep11';current=base/'readbacks/classic-q3-cadence32-elder-ep11'
 for folder in [active,current]:
  for p in folder.glob('*.json'):assert str(target).encode()not in p.read_bytes(),'active_queue_references_cache'
 native=base/'readbacks/classic-q3-cadence32-elder-ep11-short-r4-reset'
 for p in [native/'run-manifest.json',native/'process/runtime.json',native/'process/loaded-files.json']:
  if p.exists():assert str(target).encode()not in p.read_bytes(),'frozen_runtime_references_cache'
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')));unused();assert load(target.parent/'result.json')['same_identity']and(target.parent/'process-exit-status.txt').read_text().strip()=='0';before=inspect_source(True);assert before;total=sum(x.get('bytes',0)for x in before.values());assert shutil.disk_usage(nas).free>=total+4*1024**3
 write(out/'source-manifest.json',dict(kind='timelearner_retired_technical_relocation_source_cache',schema_version=1,source=str(target),source_cache_only=True,current_queue_source_or_runtime=False,files=before,total_file_bytes=total,reason='free disk for the already running scientific cadence queue; preserve complete obsolete technical-test source copy before retirement'))
 archive=out/'source-cache.tar.gz'
 with tarfile.open(archive,'w:gz',compresslevel=1,dereference=False)as tar:tar.add(target,arcname='source-a2',recursive=True)
 assert inspect_source(False)=={k:{f:v for f,v in x.items()if f!='sha256'}for k,x in before.items()};objects={n:store(out/n,nas)for n in ['source-manifest.json','source-cache.tar.gz']};write(out/'producer-result.json',dict(kind='timelearner_retired_source_cache_archived_before_deletion',schema_version=1,source=str(target),objects=objects,files=len(before),total_file_bytes=total,source_unchanged_after_archival=True,deletion_not_started=True,independent_archive_byte_verification_required=True));started=time.monotonic()
 while not(out/'independent-reader-accepted.json').exists():assert time.monotonic()-started<3600;time.sleep(10)
 accepted=load(out/'independent-reader-accepted.json');assert accepted['all_members_and_bytes_verified']and accepted['files']==len(before)and accepted['archive_sha256']==objects['source-cache.tar.gz']['sha256'];unused();assert inspect_source(False)=={k:{f:v for f,v in x.items()if f!='sha256'}for k,x in before.items()};free_before=shutil.disk_usage(base).free;shutil.rmtree(target);assert not target.exists();free_after=shutil.disk_usage(base).free;write(out/'terminal.json',dict(execution='completed',removed_source_cache=str(target),source_cache_fully_archived_and_independently_verified=True,source_manifest=objects['source-manifest.json'],archive=objects['source-cache.tar.gz'],free_before_bytes=free_before,free_after_bytes=free_after,freed_bytes=free_after-free_before,current_sources_runtimes_and_scientific_data_unchanged=True,current_queue_not_restarted=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
