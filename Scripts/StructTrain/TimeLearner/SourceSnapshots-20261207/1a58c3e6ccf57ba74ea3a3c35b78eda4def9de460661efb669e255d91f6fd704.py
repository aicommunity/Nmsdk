from pathlib import Path
import sys,os,json,hashlib,subprocess,shutil,traceback,datetime,sqlite3
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;sys.path.insert(0,'/home/user/timelearner-refactor/operators/linux-recognition-owner-fr475')
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store

def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
def digest(p):
 h=hashlib.sha256();size=0
 with p.open('rb')as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block);size+=len(block)
 return dict(bytes=size,sha256=h.hexdigest())
try:
 write(c/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));q=load(c/'request.json');base=Path('/home/user/timelearner-refactor/readbacks/Classic1408-independent-fr520');target=base/'restored';assert target.resolve(strict=True)==target and target.is_dir()and not target.is_symlink()and target.parent==base;assert all(not p.is_symlink()for p in [base,*base.parents]);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';ref=q['catalog'];cp=nas/ref['relative_path'];raw=cp.read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(ref['bytes'],ref['sha256']);catalog=json.loads(raw);manifest_path=resolve(catalog['objects']['bundle.json'],nas);archive_path=resolve(catalog['objects']['primary.tar.xz'],nas);assert (base/'package/bundle.json').read_bytes()==manifest_path.read_bytes();manifest=load(manifest_path);assert len(manifest['members'])==1408;actual={path.relative_to(target).as_posix():path for path in target.rglob('*')if path.is_file()};assert set(actual)==set(manifest['members'])and not any(path.is_symlink()for path in target.rglob('*'));records=[]
 for name,expected in manifest['members'].items():assert digest(actual[name])==expected;records.append(dict(path=name,**expected))
 references=[]
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit()or int(proc.name)==os.getpid():continue
  for item in [proc/'cwd',proc/'exe',*(proc/'fd').glob('*')]:
   try:value=str(item.resolve(strict=True))
   except (OSError,PermissionError):continue
   if value==str(target)or value.startswith(str(target)+'/'):references.append(dict(pid=int(proc.name),reference=value))
  try:
   for value in (proc/'cmdline').read_bytes().split(b'\0'):
    if str(target).encode()in value:references.append(dict(pid=int(proc.name),argument_references_cache=True))
   if str(target)in(proc/'maps').read_text():references.append(dict(pid=int(proc.name),mapped_cache=True))
  except(OSError,PermissionError):pass
 assert not references,references
 db=Path('/home/user/timelearner-refactor/resource-reservations.sqlite3');connection=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True);connection.row_factory=sqlite3.Row;live_leases=[]
 for row in connection.execute("SELECT job_id,owner,resources FROM leases WHERE state='held'"):
  owner=json.loads(row['owner'])
  try:f=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split();alive=f[19]==str(owner['start_ticks'])and f[0]not in('Z','X')and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id']
  except OSError:alive=False
  if alive:
   for resource in json.loads(row['resources']):
    path=Path(resource['canonical_path'])
    if target==path or target.is_relative_to(path)or path.is_relative_to(target):live_leases.append(dict(job_id=row['job_id'],path=str(path)))
 connection.close();assert not live_leases,live_leases
 report=dict(kind='verified_reconstructible_cache_cleanup',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),target=str(target),source_catalog=ref,archive_verified=digest(archive_path),manifest_members=len(records),all_cache_member_bytes_verified=True,active_process_references=references,live_overlapping_leases=live_leases,original_failed_reader_metadata_retained=True,source_scientific_primary_not_deleted=True,members=records,free_before=shutil.disk_usage(base).free);write(c/'verified-before-delete.json',report);rec=store(c/'verified-before-delete.json',nas);assert target.resolve(strict=True)==Path('/home/user/timelearner-refactor/readbacks/Classic1408-independent-fr520/restored');shutil.rmtree(target);assert not target.exists();result=dict(execution='completed',validity='valid',deleted_only_restorable_cache=True,verified_members=1408,logical_bytes_freed=sum(r['bytes']for r in records),free_before=report['free_before'],free_after=shutil.disk_usage(base).free,verification=rec,target=str(target));write(c/'terminal.json',result);report_ref=store(c/'terminal.json',nas);bundle=c/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);catalog=dict(kind='verified_Elder_old_reader_restore_cache_cleanup',schema_version=1,result=result,objects={name:store(c/name,nas)for name in ['worker.py','request.json','controls.bundle','verified-before-delete.json','terminal.json']},controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip());path=nas/'operations/timelearner/cache-cleanup-elder-fr675.json';assert not path.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();path.write_bytes(raw);assert path.read_bytes()==raw;write(c/'published.json',dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
