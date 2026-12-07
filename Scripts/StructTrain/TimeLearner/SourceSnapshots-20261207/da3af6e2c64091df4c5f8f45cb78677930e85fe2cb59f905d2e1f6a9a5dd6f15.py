from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import os,json,re
AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');R=D/'archive/objects/sha256';rows=[];n=0;total=0;only=0;onlybytes=0
for folder in R.iterdir():
 if not folder.is_dir()or folder.is_symlink():continue
 for p in folder.iterdir():
  if not re.fullmatch('[0-9a-f]{64}',p.name)or not p.is_file():continue
  n+=1;size=p.stat().st_size;total+=size;q=AR/'objects/sha256'/p.name[:2]/p.name
  if not q.exists():
   only+=1;onlybytes+=size
   if len(rows)<8:rows.append(dict(sha256=p.name,bytes=size,Data2_path=str(p),canonical_Data4_object_missing=True))
print(json.dumps(dict(Data2_archive_objects=n,Data2_archive_object_logical_bytes=total,objects_without_same_hash_path_in_Data4_archive=only,logical_bytes_without_Data4_object=onlybytes,examples=rows,Data2_top=[p.name for p in D.iterdir()])))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=300)
(T/'tl-data2-archive-object-coverage-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-4000:],p.stderr[-1200:])
