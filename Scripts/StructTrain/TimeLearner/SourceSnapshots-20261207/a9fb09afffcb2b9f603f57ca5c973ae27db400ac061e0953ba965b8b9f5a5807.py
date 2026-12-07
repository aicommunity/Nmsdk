from pathlib import Path
import os,json,hashlib,datetime,shutil
D=Path('E:/Science-Repo/TimeLearner-Documents').resolve(strict=True);O=D/'_Maintenance/2026-12-06-storage-cleanup';T=Path(os.environ['TEMP'])
plan=json.loads((O/'document-support-retirement-plan.json').read_bytes());receipt=json.loads((O/'document-support-external-verification.json').read_bytes());local=json.loads((O/'document-support-archive-local.json').read_bytes())
assert receipt['all_archive_members_verified']and receipt['archive_reference']['sha256']==local['sha256']and receipt['member_files']==len(plan['rows'])
editable=json.loads((O/'editable-documents-preserved.json').read_bytes());rows=[];linked=[]

def check(r,link_filter=False):
 p=D/r['path'];assert p.is_relative_to(D)and p.resolve(strict=True)==p and all(not q.is_symlink()and not q.is_junction()for q in(p,*p.parents))
 assert p.suffix.lower()not in('.docx','.docm','.odt','.xlsx','.xlsm','.pptx')
 h=hashlib.sha256()
 with p.open('rb')as f:
  a=os.fstat(f.fileno())
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 ident=lambda q:(q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns,q.st_nlink)
 assert ident(a)==ident(z)and h.hexdigest()==r['sha256']and(a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(r['ino'],r['bytes'],r['mtime_ns'],r['ctime_ns']),r['path']
 return a.st_nlink

def editable_unchanged():
 for r in editable:
  p=D/r['path'];h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==r['sha256']and p.stat().st_size==r['bytes'],r['path']
editable_unchanged()
for r in plan['rows']:
 n=check(r)
 if n==1:rows.append(r)
 else:linked.append(dict(path=r['path'],bytes=r['bytes'],links=n,reason='small_shared_hardlink_preserved'))
selected=dict(kind='reviewed_document_support_unlink_selection',archive_reference=receipt['archive_reference'],rows=rows,small_shared_hardlinks_retained=linked,editable_documents_verified=len(editable))
(O/'document-support-selected-unlink-plan.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2),'utf8')
before=shutil.disk_usage(D).free;removed=0;total=0
with(O/'document-support-unlink-journal.jsonl').open('x',encoding='utf8')as j:
 def emit(x):j.write(json.dumps(x,ensure_ascii=False)+'\n');j.flush();os.fsync(j.fileno())
 emit(dict(event='all_source_and_archive_preimages_verified',files=len(rows),archive_reference=receipt['archive_reference']))
 for start in range(0,len(rows),64):
  batch=rows[start:start+64]
  for r in batch:assert check(r)==1
  emit(dict(event='batch_unlink_intent',rows=[dict(path=r['path'],bytes=r['bytes'],sha256=r['sha256'])for r in batch]))
  for r in batch:
   p=D/r['path'];assert p.resolve(strict=True)==p and p.is_relative_to(D);p.unlink();removed+=1;total+=r['bytes']
  emit(dict(event='batch_unlinked',paths=[r['path']for r in batch]))
  if start%2048==0:print('Retired',removed,'files',flush=True)
 editable_unchanged()
 result=dict(kind='TimeLearner_historical_document_support_retired_after_M40_verification',files_removed=removed,logical_bytes_removed=total,shared_hardlink_files_retained=len(linked),shared_hardlink_bytes_retained=sum(r['bytes']for r in linked),editable_documents_verified_unchanged=len(editable),archive_reference=receipt['archive_reference'],free_bytes_before=before,free_bytes_after=shutil.disk_usage(D).free,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
 emit(dict(event='complete',**result))
parents={p for r in rows for p in(D/r['path']).parents if p!=D and p.is_relative_to(D)}
for p in sorted(parents,key=lambda p:len(p.parts),reverse=True):
 try:p.rmdir()
 except OSError:pass
(O/'document-support-retirement-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');(T/'tl-document-support-retirement-result-20261206.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result),flush=True)
