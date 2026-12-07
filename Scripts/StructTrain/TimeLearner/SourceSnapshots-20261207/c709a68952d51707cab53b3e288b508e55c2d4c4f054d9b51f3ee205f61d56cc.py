from pathlib import Path
import json,os
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
for p in (D/'ScientificEvidenceCredit-20261203.json',T/'tl-matched-core-twelve-bound-phase-records-20261203.json'):
 d=json.loads(p.read_bytes());print(p.name,list(d)if isinstance(d,dict)else('list',len(d)))
 if isinstance(d,dict):
  for k,v in d.items():
   print(k,type(v).__name__,len(v)if hasattr(v,'__len__')else v)
   if isinstance(v,list)and v: print('first',str(v[0])[:1000])
