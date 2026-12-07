from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])));from tl_remote_api_20261130 import remote
w=r'''from pathlib import Path
import sys,json,hashlib,shutil
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-bundle-inventory-73e87-20261201';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.runtime import file_record
S=B/'jobs/classic-rs-capacitance-matched-cold-pair-win8-20261130-r4/C-On';N=S/'train/native';ex=json.loads((N/'execution.json').read_bytes());rt=B/'jobs/classic-rs-capacitance-matched-cold-pair-win8-20261130-r4/native-runtime.json';rv=json.loads(rt.read_bytes());p=N/ex['package_path'];j=json.loads((N/'job.json').read_bytes());owners={}
for path in[B/'controls/classic-rs-capacitance-matched-cold-pair-win8-20261130-r4/owner.json',B/'controls/Win8-ClassicRs-COn-cold-full-primary-20261130/owner.json',B/'controls/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3/owner.json']:
 owners[str(path)]=json.loads(path.read_bytes())
print(json.dumps(dict(source_case=str(S),execution=file_record(N/'execution.json'),source_job=file_record(N/'job.json'),job_digest=j['sha256'],package_path=str(p),package_size=p.stat().st_size,training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],runtime=file_record(rt),native_sdk=rv['windows_source_root'],source_closure=rv['source_closure'],old_backend=rv['windows_backend'],new_backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py'),owners=owners,disk_free=shutil.disk_usage(B).free)))
'''
l=r'''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments');M=B/'readbacks/Win8-ClassicRs-COn-cold-independent-full-audit4-20261130';p=M/'terminal.json';raw=p.read_bytes();v=json.loads(raw);print(json.dumps(dict(terminal=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),execution=v['execution'],catalogue=v['catalogue'],receipt=v['receipt'])))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 futures=[('Win8',pool.submit(remote,'Win8-COn-actual-recognition-local-source-20261201','8',w,'C:/Python313/python.exe')),('Reader4',pool.submit(remote,'Win8-COn-independent-full-audit-closure-20261201','4',l))]
 for name,f in futures:
  try:print(json.dumps(dict(role=name,result=f.result()),indent=2))
  except Exception as e:print(json.dumps(dict(role=name,error=repr(e))))
