from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-closed-order-archive-reader-metadata-20261201';O=B/'readbacks'/J
sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
files={}
for name in ['tests.json','actual-catalogue.json','terminal.json','failure.json']:
 p=O/name
 if p.is_file():files[name]=dict(record=file_record(p),value=json.loads(p.read_bytes()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files=files)))
'''
print(json.dumps(remote('M40-order-reader-metadata-current-20261201','17',s,timeout=60),ensure_ascii=False))
