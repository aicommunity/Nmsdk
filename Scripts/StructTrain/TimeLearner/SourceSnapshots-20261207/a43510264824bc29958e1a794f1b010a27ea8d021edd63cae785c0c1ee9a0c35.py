from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
win=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');job='classic-rs-quarter-budget32-cold-win14-20261201';J=B/'jobs'/job;C=B/'controls'/job
out={}
for D in [C,J/'train',J/'train/native',J/'train/process']:
 row=dict(files=[p.name for p in D.iterdir()]if D.is_dir()else[])
 for name in ['result.json','failure.json','startup-failure.json','execution.json','process-result.json','whole-group-closure.json']:
  p=D/name
  if p.is_file()and p.stat().st_size<=1024**2:row[name]=json.loads(p.read_bytes())
 for name in ['stdout.log','stderr.log','worker.log']:
  p=D/name
  if p.is_file():
   with p.open('rb')as f:f.seek(max(0,p.stat().st_size-3500));row[name]=f.read().decode('utf8',errors='replace')
 out[str(D)]=row
print(json.dumps(out))
'''
proof=r'''from pathlib import Path
import json,sys,subprocess
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/runtime-transition-policy-adadefa6c125-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
O=B/'readbacks/Jump12-split-output-archive-contract26-20261202';state=inspect(O/'process/contained')
print(json.dumps(dict(terminal=file_record(O/'terminal.json'),tests=file_record(O/'tests.json'),tests_value=json.loads((O/'tests.json').read_bytes()),contained=state,limits=json.loads((O/'process/contained/limits-readback.json').read_bytes()),new_Native_calls=0)))
'''
m40=r'''from pathlib import Path
import json,sys,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/parallel-runtime-transition-adadefa6c125-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
job='classic-rs-balanced-short16-parallel4-refresh-m40-20261202';S=B/'readbacks'/job;C=B/'requests'/job
q=json.loads((C/'request.json').read_bytes());t=json.loads((S/'terminal.json').read_bytes())
print(json.dumps(dict(request=file_record(C/'request.json'),terminal=file_record(S/'terminal.json'),owner=file_record(S/'owner.json'),control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),source_directories=[str(S),t['calculation_output']],model_revision=q['model_revision'],threshold=q['threshold'],expected_case_ids=sorted(r['case_id']for r in t['cases']),source_unit=q['unit'],source_request_schema=q['schema_version'],runtime=q['runtime'],source_manifest=q['source_manifest'],original_training_outcome=t['original_training_outcome'])))
'''
def one(t):
 name,ip,s,py=t
 try:return dict(name=name,access='ok',observation=remote(name+'-20261202',ip,s,py=py,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,[('Win14-train-failure','14',win,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('split-archive26-proof','12',proof,'python3'),('split-archive-M40-source','17',m40,'python3')]))
(T/'tl-archive-source-and-Win14-failure-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
