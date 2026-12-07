from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');C=B/'requests/branch-rs-tau-cquarter-cadence32-jump12-20261201';q=json.loads((C/'request.json').read_bytes());A=Path(q['actor'])if'actor'in q else B/'operators/frozen-cadence-91d2b4f25720-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+C.name+'.service','-p','MainPID','-p','InvocationID'],text=True).splitlines())
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),request=q,request_record=file_record(C/'request.json'),campaign=json.loads((C/'campaign.json').read_bytes()),campaign_record=file_record(C/'campaign.json'),owner=file_record(B/'readbacks'/C.name/'owner.json'),actor=str(A),actor_commit=subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip(),unit_state=state,completed_cases=len(list((B/'readbacks'/C.name).glob('*-result.json'))))))
'''
print(json.dumps(remote('Jump12-parallel-order-source-inputs-20261201','12',s,timeout=60),ensure_ascii=False))
