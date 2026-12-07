from pathlib import Path
import json,collections
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
for n in ('PropertyReview.coverage.json','ParameterContractStatusReconciliation.json','PropertyReview.json','PropertySourceRefresh-20261201.json'):
 v=json.loads((R/n).read_bytes());print(n)
 print(json.dumps({k:({'keys':list(x),'count':len(x)}if isinstance(x,dict)else{'count':len(x),'first':x[0]if x else None}if isinstance(x,list)else x)for k,x in v.items()},ensure_ascii=False)[:8000])
