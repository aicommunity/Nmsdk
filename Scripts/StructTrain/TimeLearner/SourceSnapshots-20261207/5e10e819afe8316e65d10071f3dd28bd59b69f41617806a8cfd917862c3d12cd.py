import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys
from pathlib import Path
B=Path('/home/user/Nmsdk-experiments');AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(B/'operators/matched-physical-485c2ee51047-20261204'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
out=dict(metadata_device=B.stat().st_dev,archive_device=AR.stat().st_dev,data2_device=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData').stat().st_dev,pools={})
for p in B.glob('*.sqlite3'):
 try:
  x=Reservations.open_existing(p).inspect()
  if x['disk_device']==AR.stat().st_dev:out['pools'][p.name]={k:x[k]for k in ['schema_version','capacity','reserved','available','disk_device']}
 except Exception:pass
print(json.dumps(out))
'''
r=remote('ClassicRs-archive-volume-admission-20261204','12',s,timeout=50);(T/'tl-ClassicRs-archive-volume-admission-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
