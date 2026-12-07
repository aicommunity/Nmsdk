from pathlib import Path,PurePosixPath
import os,json,hashlib,concurrent.futures,collections,time,subprocess
T=Path(os.environ['TEMP']).resolve(strict=True);D=Path('E:/Science-Repo/TimeLearner-Documents');M=Path('E:/Science-Repo/nmsdk-git')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        z=os.fstat(f.fileno())
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
        y=os.fstat(f.fileno())
    assert(z.st_size,z.st_mtime_ns,z.st_ino)==(y.st_size,y.st_mtime_ns,y.st_ino)
    return h.hexdigest(),z
archives=[D/r['path']for r in json.loads((T/'tl-documents-local-archives-20261206.json').read_bytes())]
with concurrent.futures.ThreadPoolExecutor(2)as pool:ah=list(pool.map(sha,archives))
bysha=collections.defaultdict(list)
for p,(h,z)in zip(archives,ah):bysha[h].append((p,z))
restore_roots=[];manifests=[]
for base,ds,fs in os.walk(D,followlinks=False):
 p=Path(base)
 if p.name.lower()in('restored','independent-restored','restored-source','source-restored','restored-primary'):restore_roots.append(p)
 if'bundle.json'in fs:
  b=p/'bundle.json'
  if b.stat().st_size>16*1024**2:continue
  try:x=json.loads(b.read_bytes())
  except(ValueError,UnicodeDecodeError):continue
  if x.get('kind')=='compact_native_primary'and isinstance(x.get('members'),dict):manifests.append((b,x))
groups=[];keepers=[];seq=0
def ref(digest,size):return dict(sha256=digest,bytes=size)
for manifest,x in manifests:
 choices=bysha.get(x.get('archive_sha256'),[])
 if not choices:continue
 arc,az=choices[0]
 if az.st_size!=x['archive_bytes']:continue
 h,mz=sha(manifest);mref=ref(h,mz.st_size);aref=ref(x['archive_sha256'],az.st_size)
 top=D/manifest.relative_to(D).parts[0]
 for root in restore_roots:
  if not root.is_relative_to(top):continue
  members=x['members'];names=[n for n in members if'..'not in PurePosixPath(n).parts and not PurePosixPath(n).is_absolute()]
  present=[n for n in names if(root/Path(n)).is_file()]
  if not present:continue
  rows=[];mismatches=[]
  for name in present:
   p=root/Path(name)
   if p.suffix.lower()in('.docx','.docm','.odt'):continue
   expected=members[name];z=p.lstat()
   if z.st_file_attributes&1024:continue
   if z.st_size!=expected['bytes']:mismatches.append(dict(path=str(p),reason='size'));continue
   h,z=sha(p)
   if h!=expected['sha256']:mismatches.append(dict(path=str(p),reason='sha256'));continue
   rows.append(dict(path=str(p),sha256=h,bytes=z.st_size,mtime_ns=z.st_mtime_ns,ctime_ns=z.st_ctime_ns,ino=z.st_ino))
  if rows:
   seq+=1;groups.append(dict(id='documents-restore-'+str(seq),root=str(root),manifest=str(manifest),manifest_reference=mref,archive=str(arc),archive_reference=aref,files=rows,mismatches=mismatches,editable_files_never_targets=True))
   print('Verified restored cache',seq,round(sum(r['bytes']for r in rows)/1024**2,1),'MiB',flush=True)
   keepers.extend([mref,aref])
# Only loose, untracked cache files that already have a production external
# reference can enter the main user checkout retirement candidate list.
prefix=M/'Reports/StructTrain/TimeLearner';report=[];unreferenced=[]
p=subprocess.run(['git','-C',str(M),'ls-files','--others','--exclude-standard','Reports/StructTrain/TimeLearner'],capture_output=True,check=True,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'})
for name in p.stdout.decode('utf8').splitlines():
 f=M/name
 if not f.is_file()or'axone'in name.lower():continue
 side=Path(str(f)+'.archive.json')
 if not side.is_file():unreferenced.append(name);continue
 try:r=json.loads(side.read_bytes())
 except(ValueError,UnicodeDecodeError):unreferenced.append(name);continue
 if r.get('kind')!='nmsdk_structtrain_external_object':unreferenced.append(name);continue
 z=f.lstat()
 if z.st_file_attributes&1024 or z.st_size!=r.get('bytes'):unreferenced.append(name);continue
 h,z=sha(f)
 if h!=r['sha256']:unreferenced.append(name);continue
 report.append(dict(path=str(f),sha256=h,bytes=z.st_size,mtime_ns=z.st_mtime_ns,ctime_ns=z.st_ctime_ns,ino=z.st_ino,keeper=r,reference_file=str(side)))
 keepers.append(r)
out=dict(kind='TimeLearner_local_cache_retirement_candidates',schema_version=1,documents_root=str(D),main_checkout=str(M),restored_groups=groups,main_report_files=report,main_report_unverified_retained=unreferenced,archive_keepers=[dict(sha256=h,bytes=b)for h,b in sorted({(r['sha256'],r['bytes'])for r in keepers})],all_targets_require_fresh_remote_keeper_verification=True,protected_editable_documents=True,protected_Axone=True)
(T/'tl-cleanup-local-cache-retirement-candidates-20261206.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
files={r['path']:r for g in groups for r in g['files']};print(json.dumps(dict(restored_groups=len(groups),restored_files=len(files),restored_GiB=round(sum(r['bytes']for r in files.values())/1024**3,3),report_files=len(report),report_GiB=round(sum(r['bytes']for r in report)/1024**3,3),unreferenced_report_files_retained=len(unreferenced),keeper_objects=len(out['archive_keepers']))))
