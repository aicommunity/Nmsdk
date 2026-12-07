from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
r={}
for p in [B/'resource-reservations.sqlite3',B/'resource-reservations-disk2tb.sqlite3']:
 if p.exists():r[str(p)]=Reservations.open_existing(p).inspect()
print(json.dumps(r))
'''
v=remote('M40-Ctrim-capacity-readback','17',s)
for name,r in v.items():print(name, {k:v for k,v in r.items()if k not in ['leases','resources']})
