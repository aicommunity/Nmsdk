from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import sys,json,shutil
sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/fourth-reset-78a95aff-20261130')
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
p=Path('/media/user/Data/TimeLearnerRefactor/resource-reservations-disk2tb.sqlite3');r=Reservations.read_snapshot(p);D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');print(json.dumps(dict(capacity=r.get('capacity'),reserved=r.get('reserved'),available=r.get('available'),held=sum(x['state']=='held'for x in r['leases']),data_marker=json.loads((D/'data.root.json').read_bytes()),free_bytes=shutil.disk_usage(D).free)))
'''
print(json.dumps(remote('M40-Data2-published-report-cache-capacity-preflight','17',s))[:2000])
