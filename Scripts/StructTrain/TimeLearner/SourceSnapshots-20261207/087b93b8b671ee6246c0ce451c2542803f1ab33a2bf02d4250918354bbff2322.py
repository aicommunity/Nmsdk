from pathlib import Path
import json
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
for n in ('StructuralInhibitionScientificProgress-20261203.json','InhibitionFrozenRecognitionResults-20261203.json','ClassicNsBothCompleteRecognitionPrimary-20261203.json'):
 v=json.loads((R/n).read_bytes());print(n)
 print(json.dumps({k:(list(x.keys())if isinstance(x,dict)else {'count':len(x),'first_keys':list(x[0])if x and isinstance(x[0],dict)else None}if isinstance(x,list)else x)for k,x in v.items()},ensure_ascii=False))
 if isinstance(v.get('cases'),list):
  for row in v['cases']:print(json.dumps({k:x for k,x in row.items()if k in ('case_id','Train','train','training','training_state','training_outcome','status','recognition','native_Train','job_id','state')},ensure_ascii=False)[:1600])
