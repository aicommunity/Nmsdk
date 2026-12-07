from pathlib import Path
import json,os
T=Path(os.environ['TEMP'])
for n in ['tl-cleanup-local-sizes-20261206.json','tl-cleanup-local-Git-inventory-20261206.json']:
 x=json.loads((T/n).read_bytes());print(n,type(x).__name__)
 rows=x if isinstance(x,list)else x.get('roots',[])
 print('rowkeys',list(rows[0])if rows else [])
 if 'Git'in n:
  for r in rows:
   if 'axone'in r.get('path',''):print(json.dumps({k:v for k,v in r.items()if k not in('top','worktrees','dirty','ignored','status','untracked','refs')},ensure_ascii=False)[:2200])
 else:
  for r in rows[:3]:print(json.dumps(r,ensure_ascii=False)[:600])
