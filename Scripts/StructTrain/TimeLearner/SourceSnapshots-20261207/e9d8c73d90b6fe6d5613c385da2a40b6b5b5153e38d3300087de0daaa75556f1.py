from pathlib import Path
import os,collections,json
D=Path('E:/Science-Repo/TimeLearner-Documents')
for name in ['2026-11-25-cap8-recognition-el2','2026-11-23-branch-count-predecessor-h1','2026-11-26-cap24-short-cadence-pair-fc14','2026-11-19-revision4-review']:
 p=D/name;z=collections.Counter();large=[]
 for b,ds,fs in os.walk(p):
  for n in fs:
   f=Path(b)/n;s=f.stat().st_size;rel=f.relative_to(p);z[rel.parts[0]]+=s
   if s>50*1024**2:large.append((round(s/1024**2,1),str(rel)))
 print(name,json.dumps(dict(top_MiB=[(k,round(v/1024**2,1))for k,v in z.most_common(9)],large=sorted(large,reverse=True)[:6]),ensure_ascii=False))
