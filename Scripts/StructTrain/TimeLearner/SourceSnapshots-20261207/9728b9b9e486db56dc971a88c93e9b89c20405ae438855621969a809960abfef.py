from pathlib import Path
import json,os,stat,hashlib,shutil,datetime
T=Path(os.environ['TEMP']).resolve(strict=True)
plan=json.loads((T/'tl-cleanup-local-cache-retirement-candidates-20261206.json').read_bytes())
proof=json.loads((T/'tl-cleanup-keepers-verified-20261206.json').read_bytes())
D=Path('E:/Science-Repo/TimeLearner-Documents').resolve(strict=True)
assert str(D)==plan['documents_root'] and not D.is_symlink()and not D.is_junction()
verified={(r['sha256'],r['bytes'])for r in proof['objects']if r['verified']}
assert not proof['heartbeat_errors']and proof['lease_released']
targets={};groups=[]
for g in plan['restored_groups']:
 if not all((r['sha256'],r['bytes'])in verified for r in(g['manifest_reference'],g['archive_reference'])):continue
 groups.append(g)
 for r in g['files']:
  if r['path']in targets:assert targets[r['path']]['sha256']==r['sha256']
  targets[r['path']]=r
assert targets
def check(r,hash_bytes):
 p=Path(r['path']);assert p.is_absolute()and p.resolve(strict=True)==p and p.is_relative_to(D)
 assert p.suffix.lower()not in('.docx','.docm','.odt')and'.git'not in p.parts
 assert all(not q.is_symlink()and not q.is_junction()for q in(p,*p.parents))
 z=p.lstat();assert stat.S_ISREG(z.st_mode)and not z.st_file_attributes&1024
 # The producer captured identity with fstat. Windows Python3.13 lstat.ctime
 # exposes creation time while fstat.ctime exposes change time; compare like
 # with like, retaining all original identity fields and fresh byte checks.
 with p.open('rb')as f:
  a=os.fstat(f.fileno())
  assert(a.st_size,a.st_mtime_ns,a.st_ctime_ns,a.st_ino)==(r['bytes'],r['mtime_ns'],r['ctime_ns'],r['ino']),(str(p),'file identity changed')
  if hash_bytes:
   h=hashlib.sha256()
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
   assert h.hexdigest()==r['sha256'],str(p)
  b=os.fstat(f.fileno());assert(a.st_size,a.st_mtime_ns,a.st_ctime_ns,a.st_ino)==(b.st_size,b.st_mtime_ns,b.st_ctime_ns,b.st_ino)
 return p
for r in targets.values():check(r,False)
O=D/'_Maintenance/2026-12-06-storage-cleanup';O.mkdir(parents=True,exist_ok=False)
shutil.copyfile(T/'tl-cleanup-local-cache-retirement-candidates-20261206.json',O/'cache-retirement-reviewed-plan.json')
shutil.copyfile(T/'tl-cleanup-keepers-verified-20261206.json',O/'verified-external-keepers.json')
before=shutil.disk_usage(D).free;removed=[];logical=0
with(O/'cache-unlink-journal.jsonl').open('x',encoding='utf8')as journal:
 for r in targets.values():
  p=check(r,True)
  journal.write(json.dumps(dict(event='unlink_intent',path=str(p),sha256=r['sha256'],bytes=r['bytes']),ensure_ascii=False)+'\n');journal.flush();os.fsync(journal.fileno())
  p.unlink();assert not p.exists();logical+=r['bytes'];removed.append(str(p))
  journal.write(json.dumps(dict(event='unlinked',path=str(p)),ensure_ascii=False)+'\n');journal.flush();os.fsync(journal.fileno())
for g in sorted(groups,key=lambda g:-len(Path(g['root']).parts)):
 root=Path(g['root'])
 if not root.exists():continue
 assert root.resolve()==root and root.is_relative_to(D)
 for parent,dirs,files in os.walk(root,topdown=False,followlinks=False):
  p=Path(parent)
  if not p.is_symlink()and not p.is_junction():
   try:p.rmdir()
   except OSError:pass # Protected DOCX or unverified extra files stay in place.
result=dict(kind='retired_byte_verified_Documents_restoration_caches',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files_removed=len(removed),logical_bytes_removed=logical,disk_free_before=before,disk_free_after=shutil.disk_usage(D).free,external_keepers_retained=True,editable_documents_deleted=0,source_root=str(D),journal=str(O/'cache-unlink-journal.jsonl'))
(O/'cache-retirement-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
(T/'tl-cleanup-documents-cache-deletion-result-20261206.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(result,ensure_ascii=False))
