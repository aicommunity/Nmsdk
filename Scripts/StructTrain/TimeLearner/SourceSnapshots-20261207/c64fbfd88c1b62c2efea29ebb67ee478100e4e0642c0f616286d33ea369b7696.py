from pathlib import Path,PurePosixPath
import json,os,tarfile,hashlib,datetime
T=Path(os.environ['TEMP']);D=Path('E:/Science-Repo/TimeLearner-Documents');O=D/'_Maintenance/2026-12-06-storage-cleanup';P=T/'TimeLearner-document-support-20261206-a1.tar.xz';plan=json.loads((O/'document-support-retirement-plan.json').read_bytes())
expected={'files/'+r['path']:r for r in plan['rows']};seen={};regular={};hardlinks=0
with tarfile.open(P,'r:xz')as tar:
 for member in tar:
  if member.name=='support-inventory.json':
   assert member.isfile();inv=json.loads(tar.extractfile(member).read());assert inv['members']=={r['path']:dict(bytes=r['bytes'],sha256=r['sha256'])for r in plan['rows']};continue
  q=PurePosixPath(member.name);assert not q.is_absolute()and'..'not in q.parts and member.name in expected and member.name not in seen
  r=expected[member.name]
  if member.islnk():
   assert member.size==0 and member.linkname in regular
   v=regular[member.linkname];assert v['sha256']==r['sha256']and v['bytes']==r['bytes'];hardlinks+=1
  else:
   assert member.isfile()and member.size==r['bytes'];h=hashlib.sha256();n=0
   with tar.extractfile(member)as f:
    for b in iter(lambda:f.read(1024**2),b''):h.update(b);n+=len(b)
   assert h.hexdigest()==r['sha256']and n==r['bytes'];regular[member.name]=r
  seen[member.name]=r
 assert set(seen)==set(expected)
h=hashlib.sha256()
with P.open('rb')as f:
 for b in iter(lambda:f.read(1024**2),b''):h.update(b)
result=dict(kind='TimeLearner_document_support_local_archive_verified',path=str(P),sha256=h.hexdigest(),bytes=P.stat().st_size,member_files=len(expected),source_logical_bytes=plan['logical_bytes'],all_member_hashes_verified=True,regular_members=len(regular),backward_hardlink_references_verified=hardlinks,source_files_removed=0)
(O/'document-support-archive-local.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');(T/'tl-document-support-archive-local-20261206.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result),flush=True)
