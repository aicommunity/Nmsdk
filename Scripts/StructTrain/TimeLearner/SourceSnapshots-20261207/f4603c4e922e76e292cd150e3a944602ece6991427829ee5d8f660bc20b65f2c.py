from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-BranchRs-cadence32-Data2-independent-gallery-20261201';O=B/'readbacks'/J;sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
state=subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0'in state
print(json.dumps(dict(cache='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/'+J,proof=file_record(O/'restoration.json'),request=file_record(B/'requests'/J/'request.json'),failure=file_record(O/'failure.json'),state=state)))
'''
print(json.dumps(remote('M40-restoration-reuse-records-20261201','17',s,timeout=60),ensure_ascii=False))
