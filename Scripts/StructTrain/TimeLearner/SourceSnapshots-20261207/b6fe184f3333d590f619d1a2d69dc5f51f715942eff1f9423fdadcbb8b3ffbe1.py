from pathlib import Path
import json,collections
D=Path('Docs/StructTrain/TimeLearner')
for name in ['PropertyReview.json','PropertyReview.coverage.json','ParameterContractStatusReconciliation.json','PropertyOwnershipReconciliation-20261110.json','PropertySourceRefresh-20261201.json']:
 d=json.loads((D/name).read_bytes());print(name, list(d)if isinstance(d,dict)else('list',len(d)))
 if name=='PropertyReview.coverage.json':print(json.dumps(d,ensure_ascii=False)[:4500])
 if name=='PropertyReview.json':
  for k,v in d.items():
   if isinstance(v,list):print(k,len(v),'first',str(v[:1])[:900])
