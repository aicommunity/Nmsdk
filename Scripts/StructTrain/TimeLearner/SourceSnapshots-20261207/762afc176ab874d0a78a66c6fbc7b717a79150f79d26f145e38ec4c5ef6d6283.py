from pathlib import Path
import os,json,hashlib,tarfile,io,ast,subprocess,shlex
T=Path(os.environ['TEMP']);D=Path('E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner');M=D/'_Maintenance/2026-12-06-storage-cleanup';assert(M/'relocation-result.json').is_file()
P=T/'TimeLearner-storage-cleanup-evidence-20261206-a1.tar.xz';assert not P.exists();rows=[]
for base,ds,fs in os.walk(M,followlinks=False):
 for n in fs:
  p=Path(base)/n;assert not p.is_symlink()and not p.is_junction();h=hashlib.sha256()
  with p.open('rb')as f:
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  rows.append(dict(path=p.relative_to(M).as_posix(),sha256=h.hexdigest(),bytes=p.stat().st_size))
inv=dict(kind='TimeLearner_storage_cleanup_inventory',schema_version=1,source_root=str(M),members={r['path']:dict(bytes=r['bytes'],sha256=r['sha256'])for r in rows})
raw=json.dumps(inv,sort_keys=True,ensure_ascii=False).encode('utf8')
with tarfile.open(P,'x:xz',preset=1)as tar:
 info=tarfile.TarInfo('support-inventory.json');info.size=len(raw);tar.addfile(info,io.BytesIO(raw))
 for r in rows:tar.add(M/r['path'],arcname='files/'+r['path'],recursive=False)
h=hashlib.sha256()
with P.open('rb')as f:
 for b in iter(lambda:f.read(1024**2),b''):h.update(b)
info=dict(path=str(P),sha256=h.hexdigest(),bytes=P.stat().st_size,member_files=len(rows),source_logical_bytes=sum(r['bytes']for r in rows))
mod=ast.parse((T/'tl_publish_document_support_20261206.py').read_text('utf-8-sig'));S=next(ast.literal_eval(n.value)for n in mod.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='S'for t in n.targets))
for old,new in [('readbacks/document-support-local-consolidation-20261206-a1','readbacks/storage-cleanup-evidence-20261206-a1'),('M40-document-support-local-consolidation-20261206-a1','M40-storage-cleanup-evidence-20261206-a1'),('TimeLearner_document_support_inventory','TimeLearner_storage_cleanup_inventory'),('TimeLearner_document_support_external_archive_verified','TimeLearner_storage_cleanup_evidence_external_archive_verified'),('maintenance/2026-12-06/document-support-local-consolidation-a1.json','maintenance/2026-12-06/storage-cleanup-evidence-a1.json')]:
 assert S.count(old)==1,(old,S.count(old));S=S.replace(old,new,1)
s=S.replace('INFO',repr(info));ast.parse(s)
cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -c '+shlex.quote(s)]
with P.open('rb')as f:p=subprocess.run(cmd,stdin=f,capture_output=True,text=True,encoding='utf8',timeout=300)
(T/'tl-storage-cleanup-evidence-archive-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
assert p.returncode==0,p.stderr[-2000:];x=json.loads(p.stdout);assert x['all_archive_members_verified']and x['archive_reference']['sha256']==info['sha256']
(M/'cleanup-evidence-external-verification.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8');(T/'tl-storage-cleanup-evidence-external-reference-20261206.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(x),flush=True)
