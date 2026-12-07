from pathlib import Path
import json,os
T=Path(os.environ['TEMP'])
for n in ['tl-cleanup-M40-quick-inventory-20261206.json','tl-cleanup-server-4-inventory-20261206.json']:
 x=json.loads((T/n).read_bytes());print(n,list(x)[:10])
 if 'inventory'in x: print('ledgers',[(r['path'],len(r.get('held',[])))for r in x['inventory'].get('ledgers',[])])
 elif 'stdout'in x:
  y=json.loads(x['stdout']);print('payloadkeys',list(y)[:15]);print('ledgers',y.get('ledgers',[])if len(str(y.get('ledgers',[])))<1000 else 'large')
