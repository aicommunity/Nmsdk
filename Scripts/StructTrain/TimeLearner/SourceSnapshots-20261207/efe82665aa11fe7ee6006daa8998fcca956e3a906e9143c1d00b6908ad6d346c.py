from pathlib import Path
import json,os
T=Path(os.environ['TEMP']);p=T/'tl-cleanup-local-Git-inventory-20261206.json';x=json.loads(p.read_bytes())
print(type(x).__name__,list(x)[:8]if isinstance(x,dict)else len(x))
for r in (x if isinstance(x,list)else x.get('roots',[])):
 if any(w in str(r.get('path',''))for w in('axone','capacitance','portability','bin-script')):print(json.dumps({k:v for k,v in r.items()if k in('path','head','branch','git_common_dir','common_dir','status_counts')},ensure_ascii=False))
