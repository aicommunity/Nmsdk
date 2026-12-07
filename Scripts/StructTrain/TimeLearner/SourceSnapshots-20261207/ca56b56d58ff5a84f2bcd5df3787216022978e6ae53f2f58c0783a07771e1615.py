from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);rows=json.loads((T/'tl-data2-published-root-references-20261206.json').read_bytes());u={r['reference']['sha256']:r for r in rows}
s=r'''
from pathlib import Path
import os,sys,json
refs=INPUTS;AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');missing=[];data2=[];both=[]
for row in refs:
 r=row['reference'];p=D/r['object'];q=AR/'objects/sha256'/r['sha256'][:2]/r['sha256']
 if not p.is_file()or p.stat().st_size!=r['bytes']:missing.append(row)
 elif q.is_file()and q.stat().st_size==r['bytes']:both.append(row)
 else:data2.append(row)
A=Path('/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204');sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
chosen=next(r for r in data2 if'BranchOffTwoTrainArchivesAccepted-20261203'in r['source']and r['reference']['bytes']>10*1024**2)
p=resolve(chosen['reference'],AR,data_root=D)
print(json.dumps(dict(published_unique_refs=len(refs),available_in_Data2_without_canonical_Data4_copy=len(data2),logical_bytes=sum(r['reference']['bytes']for r in data2),available_in_both=len(both),missing_Data2=missing,verified_required_train_example=dict(source=chosen['source'],reference=chosen['reference'],actual_path=str(p),full_SHA_verified=True),largest=[dict(source=r['source'],sha256=r['reference']['sha256'],bytes=r['reference']['bytes'])for r in sorted(data2,key=lambda r:r['reference']['bytes'],reverse=True)[:6]])))
'''.replace('INPUTS',repr(list(u.values())));ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=160)
(T/'tl-data2-published-dependency-check-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-5000:],p.stderr[-1200:])
