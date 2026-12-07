from pathlib import Path
import os,json,hashlib,tarfile,io,datetime,stat
D=Path('E:/Science-Repo/TimeLearner-Documents').resolve(strict=True);T=Path(os.environ['TEMP']);O=D/'_Maintenance/2026-12-06-storage-cleanup';P=T/'TimeLearner-document-support-20261206-a1.tar.xz'
assert not P.exists();assert O.is_dir()
editable={r['path']:r for r in json.loads((O/'editable-documents-preserved.json').read_bytes())}
protected_ext={'.docx','.docm','.odt','.xlsx','.xlsm','.pptx'}
small_text={'.md','.txt','.py','.ps1','.sh','.json','.mermaid','.mmd','.svg','.csv','.tsv','.html','.yaml','.yml','.ini','.xml','.drawio'}
protected_tops={'2026-12-01-classic-rs-88-selected-qa-a1'}
rows=[];before_files=0;before_bytes=0

def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  a=os.fstat(f.fileno())
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 assert(a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return h.hexdigest(),a
for base,ds,fs in os.walk(D,followlinks=False):
 for n in ds:
  p=Path(base)/n;assert not p.is_symlink()and not p.is_junction()
 for n in fs:
  p=Path(base)/n;assert not p.is_symlink()and not p.is_junction()
  rel=p.relative_to(D).as_posix();parts=p.relative_to(D).parts;z=p.lstat();before_files+=1;before_bytes+=z.st_size
  top=parts[0]
  if p.suffix.lower()in protected_ext or top=='_Maintenance' or top in protected_tops:continue
  # Current v7 authoring assets, final release and M4 residual evidence remain local.
  if top[:10]>='2026-12-02'and top[:4]=='2026':continue
  if len(parts)==1:continue
  if p.suffix.lower()in small_text and z.st_size<=2*1024**2:continue
  h,z=digest(p);rows.append(dict(path=rel,bytes=z.st_size,sha256=h,ino=z.st_ino,mtime_ns=z.st_mtime_ns,ctime_ns=z.st_ctime_ns))
assert rows and all(D/r['path']not in [D/q for q in editable]for r in rows)
plan=dict(kind='TimeLearner_historical_document_support_externalization',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root=str(D),protected_editable_document_count=len(editable),protected_current_v7_assets=True,rows=rows,files=len(rows),logical_bytes=sum(r['bytes']for r in rows),source_before_files=before_files,source_before_bytes=before_bytes)
(O/'document-support-retirement-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
raw=json.dumps(dict(kind='TimeLearner_document_support_inventory',schema_version=1,source_root=str(D),members={r['path']:dict(bytes=r['bytes'],sha256=r['sha256'])for r in rows}),ensure_ascii=False,sort_keys=True,allow_nan=False).encode('utf8')
print('Packing',len(rows),'files',round(plan['logical_bytes']/1024**3,3),'GiB',flush=True)
with tarfile.open(P,'x:xz',preset=1)as tar:
 info=tarfile.TarInfo('support-inventory.json');info.size=len(raw);tar.addfile(info,io.BytesIO(raw))
 for i,r in enumerate(rows):
  p=D/r['path'];h,z=digest(p);assert h==r['sha256']and z.st_size==r['bytes']
  tar.add(p,arcname='files/'+r['path'],recursive=False)
  if i%1000==0:print('Packed',i,flush=True)
print('Verifying complete archive',flush=True)
with tarfile.open(P,'r:xz')as tar:
 expected={'files/'+r['path']:r for r in rows};seen=set()
 for member in tar:
  assert member.isfile();f=tar.extractfile(member);h=hashlib.sha256();count=0
  for b in iter(lambda:f.read(1024**2),b''):h.update(b);count+=len(b)
  if member.name=='support-inventory.json':assert h.hexdigest()==hashlib.sha256(raw).hexdigest();continue
  assert member.name in expected and member.name not in seen;seen.add(member.name);r=expected[member.name]
  assert h.hexdigest()==r['sha256']and count==r['bytes']
 assert seen==set(expected)
h,z=digest(P);result=dict(kind='TimeLearner_document_support_local_archive_verified',path=str(P),sha256=h,bytes=z.st_size,member_files=len(rows),source_logical_bytes=plan['logical_bytes'],all_member_hashes_verified=True,source_files_removed=0)
(O/'document-support-archive-local.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');(T/'tl-document-support-archive-local-20261206.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result),flush=True)
