from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/split-output-archive-55405cc0632a-20261202'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
v=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();print(json.dumps(dict(capacity=v['capacity'],reserved=v['reserved'],available=v.get('available'),held=[dict(job_id=l['job_id'],demands=l.get('demands'))for l in v['leases']if l['state']=='held'])))
'''
r=remote('physical-snapshot-build-real-capacity','12',s,timeout=45);(T/'tl-physical-snapshot-build-real-capacity-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
