from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'));from Scripts.StructTrain.TimeLearner.runtime import file_record
jobs={}
for j in ['Jump12-parallel-orders-preflight-20261201','Jump12-parallel-orders-admission-current-20261201','Jump12-parallel-orders-admission-current-20261201-r2']:
 O=B/'readbacks'/j;files={}
 for p in [O/'tests.json',O/'failure.json',O/'terminal.json']:
  if p.is_file():files[p.name]=dict(record=file_record(p),value=json.loads(p.read_bytes()))
 jobs[j]=dict(state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True),files=files,request=file_record(B/'requests'/j/'request.json'))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=jobs)))
'''
v=remote('Jump12-parallel-orders-three-gates-20261201','12',s,timeout=60)
for j,x in v['jobs'].items():
 print(j,x['state'],json.dumps({n:{k:a['value'].get(k)for k in ['execution','testsRun','expected_tests','errors','failures','skipped','reason']}for n,a in x['files'].items()}))
