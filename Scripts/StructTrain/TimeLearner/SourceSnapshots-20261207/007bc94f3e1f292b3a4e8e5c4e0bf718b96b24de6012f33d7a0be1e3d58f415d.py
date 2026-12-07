from pathlib import Path
import tarfile,hashlib,json,os
base=Path('E:/Science-Repo/_local_archive_20261017')
checks=[]
for name in ['probe-direct','probe-historylogs','probe-main','probe-rootlogs']:
 p=base/name
 files=list(p.rglob('*')); assert not any(f.is_symlink() or (f.lstat().st_file_attributes & 0x400) for f in files)
 targets={f.relative_to(p).as_posix():f for f in files if f.is_file()}
 found={}
 if targets:
  for arc in ['NmsdkLocalResearch-20261017.tar.gz','NmsdkLocalResearch-Supplement-20261017.tar.gz','NmsdkLocalResearch-UnicodeLogs-20261017.tar.gz']:
   with tarfile.open(base/arc,'r|gz') as tf:
    for m in tf:
     key=m.name.removeprefix('./')
     if key in targets and m.isfile():
      data=tf.extractfile(m); h=hashlib.sha256()
      while chunk:=data.read(1024*1024):h.update(chunk)
      local=hashlib.sha256(targets[key].read_bytes()).hexdigest()
      if local==h.hexdigest():found[key]={'archive':arc,'member':m.name,'sha256':local,'bytes':m.size}
   if len(found)==len(targets):break
 checks.append({'path':str(p),'all_files_verified_duplicate':len(found)==len(targets),'files':found,'file_count':len(targets),'logical_bytes':sum(f.stat().st_size for f in targets.values())})
out=Path(os.environ['TEMP'])/'nmsdk-probe-duplicates-20261105.json';out.write_text(json.dumps(checks,indent=2),encoding='utf-8');print(json.dumps(checks,indent=2))
