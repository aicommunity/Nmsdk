from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Jump12-BranchRs-balanced-short16-Data2-full-primary-20261201';C=B/'requests'/J;O=B/'readbacks'/J
sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
files={}
for p in [C/'source-selection-tests.json',C/'startup-or-operation-failure.json',O/'failure.json',O/'terminal.json',O/'main-reservation.json']:
 if p.is_file():files[p.name]=dict(record=file_record(p),value=json.loads(p.read_bytes()))
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');v=pool.inspect()
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),reserved=v['reserved'],leases=[dict(job_id=r.get('job_id'),demands=r.get('demands'))for r in v['leases']if r['state']=='held'])))
'''
print(json.dumps(remote('balanced16-archive-current-20261201','12',s,timeout=60),ensure_ascii=False))
