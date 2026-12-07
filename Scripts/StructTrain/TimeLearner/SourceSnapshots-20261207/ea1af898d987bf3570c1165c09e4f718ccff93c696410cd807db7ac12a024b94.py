import json
from pathlib import Path
p=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner/PlanStatus-20261204.json')
d=json.loads(p.read_bytes())
print(json.dumps({k:len(v) if isinstance(v,(dict,list)) else v for k,v in d.items()},ensure_ascii=False,indent=2))
