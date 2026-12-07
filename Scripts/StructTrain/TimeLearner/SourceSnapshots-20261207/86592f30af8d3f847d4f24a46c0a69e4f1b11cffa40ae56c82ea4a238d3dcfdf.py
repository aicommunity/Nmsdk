import subprocess,json,os
from pathlib import Path
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import os,json,collections
B=Path('/home/user/timelearner-refactor');names=['closure-s06-native-service','closure-s07-native-edits','closure-s07-bounded','closure-s07-burst','source-order-fixed-a1'];out=[]
for n in names:
 p=B/n
 if not p.is_dir():continue
 caches=list(p.glob('**/CMakeCache.txt'));files=[]
 for b,ds,fs in os.walk(p):
  ds[:]=[d for d in ds if d!='.git'and not(Path(b)/d).is_symlink()]
  if 'CMakeFiles'not in Path(b).parts:continue
  for f in fs:
   x=Path(b)/f
   if f.endswith('.o')and not x.is_symlink():files.append(dict(path=str(x),bytes=x.stat().st_size))
 out.append(dict(root=str(p),caches=[str(x)for x in caches[:8]],objects=len(files),bytes=sum(r['bytes']for r in files),children=[x.name for x in p.iterdir()][:10]))
print(json.dumps(out))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=s,capture_output=True,text=True,timeout=80)
(T/'tl-cleanup-Elder-old-object-caches-inventory-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-4000:],p.stderr[-800:])
