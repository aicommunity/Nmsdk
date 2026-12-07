from pathlib import Path
import os,json,collections
D=Path('E:/Science-Repo/TimeLearner-Documents');c=collections.Counter();samples=[]
for base,ds,fs in os.walk(D):
 p=Path(base)
 if '_Maintenance'in p.parts:continue
 for n in fs:
  f=p/n
  if n.startswith('page-')and f.suffix.lower()in('.png','.jpg'):
   c[p.relative_to(D).as_posix()]+=f.stat().st_size
print(json.dumps([(k,round(v/1024**2,1))for k,v in c.most_common(12)],ensure_ascii=False))
