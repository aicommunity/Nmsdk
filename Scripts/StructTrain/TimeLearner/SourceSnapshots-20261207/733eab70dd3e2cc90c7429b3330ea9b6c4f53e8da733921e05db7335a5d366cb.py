from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
p=PAYLOAD;B=Path(p['base']);sys.path.insert(0,str(B/'operators/count-C-factor-87cb3f4e-20261130'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
rows=[]
for path in B.glob('resource-reservations*.sqlite3'):
 try:
  reg=Reservations.open_existing(path);v=reg.inspect();rows.append(dict(path=str(path),capacity=reg.capacity,reserved=v['reserved'],leases=[dict(job_id=x.get('job_id'),state=x.get('state'),demands=x.get('demands'))for x in v.get('leases',[])]))
 except BaseException as e:rows.append(dict(path=str(path),error=str(e)))
print(json.dumps(rows))
'''
for ip,b in [('12','/home/user/Nmsdk-experiments'),('17','/media/user/Data/TimeLearnerRefactor')]:
 r=remote('COn-conversion-pool-read-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b))));print(ip,json.dumps(r)[:3500])
for ip in ['12','17']:
 r=json.loads(json.loads((T/f'tl-cycle-current-new-jobs-{ip}-20261130.json').read_bytes())['stdout'])[0]['C_state'];c=r['capacitance_state'];print(ip,json.dumps(dict(params=r['parameters'],reason=r['reason'],terminal_event=r['terminal_event'],membrane_scales=c['membrane_scales'],dormant_membrane_scales=c['dormant_membrane_scales']))[:2200])
