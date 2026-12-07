from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,shutil,json
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
P=Path('/home/user/TimeLearnerCadenceOutputs');P.mkdir(exist_ok=True)
assert P.resolve(strict=True)==P and P.stat().st_dev!=B.stat().st_dev and not any(p.is_symlink()for p in [P,*P.parents]) and shutil.disk_usage(P).free>=56*1024**3
D=B/'resource-reservations-cadence-os.sqlite3'
R=Reservations.open_existing(D)if D.exists()else Reservations(D,capacity=dict(disk_bytes=32*1024**3),disk_root=P)
assert R.capacity==dict(disk_bytes=32*1024**3)and R.disk_root==P
probe=R.reserve('cadence-os-volume-production-admission-20261201',[dict(path=str(P/'preflight-only'),access='write')],ttl_seconds=60,demands=dict(disk_bytes=24*1024**3))
R.release(probe['token'],note='Admission check only; no Native and no output files written.')
print(json.dumps(dict(output_root=str(P),free=shutil.disk_usage(P).free,device=P.stat().st_dev,controller_device=B.stat().st_dev,registry=str(D),capacity=R.capacity,reserved=R.inspect()['reserved'],main_CPU_RAM_slot_still_required=True,no_native_calls=True)))
'''
print(json.dumps(remote('M40-cadence-OS-volume-admission-cycle7-20261201','17',s)))
