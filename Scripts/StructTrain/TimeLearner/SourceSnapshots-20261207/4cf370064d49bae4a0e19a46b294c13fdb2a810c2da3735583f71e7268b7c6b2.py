from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-balanced-short16-parallel4-jump12-20261201-r2';O=B/'readbacks'/J
sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
v=json.loads((O/'terminal.json').read_bytes());aux=[]
for row in v['cases']:
 if 'controller_postprocessing_recovery'in row:aux.append(row['controller_postprocessing_recovery'])
gate=B/'readbacks/Jump12-parallel-orders-admission-current-20261201-r4'
aux.extend(file_record(gate/n)for n in ['tests.json','verified-completed-cases.json','failure.json'])
controls=[]
for j in [J,J.removesuffix('-r2'),'Jump12-parallel-orders-admission-current-20261201-r4']:
 C=B/'requests'/j;controls.append(dict(path=str(C),commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_terminal=file_record(O/'terminal.json'),auxiliary_records=aux,control_repositories=controls)))
'''
print(json.dumps(remote('balanced16-archive-source-inputs-20261201','12',s,timeout=60),ensure_ascii=False))
