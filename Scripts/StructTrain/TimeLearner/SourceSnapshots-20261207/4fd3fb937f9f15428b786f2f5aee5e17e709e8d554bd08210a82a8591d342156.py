from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-two-sweep-recognition-worker-win-aq6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();op=b/'source-preparations/delay-connected-fixture-native-win-ax3'
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tasks={},files={},kernel={})
for name in('TimeLearnerPrepare-delay-connected-fixture-native-win-ax3','TimeLearner-windows-delay-connected-fixture-native-sdk-build-ax3'):
 try:r['tasks'][name]=task(name)
 except Exception as e:r['tasks'][name]=dict(observation_error=str(e))
for base in(op,b/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3'):
 for leaf in('supervisor-owner.json','preparation-result.json','preparation-error.json','source-prepared.json','build-dispatch.json','terminal.json','exception.json','preparation-process/owned-process.json','preparation-process/result.json','build-result.json','build-process/owned-process.json','build-process/result.json'):
  p=base/leaf
  if not p.is_file()or p.stat().st_size>200000:continue
  value=json.loads(p.read_bytes());name=p.relative_to(b).as_posix()
  if leaf=='source-prepared.json':value={key:value[key]for key in('prepared','root','pulse','rdk','namespace_files','controls_commit','attempt','expected_cpp_tests')}
  r['files'][name]=value
  if leaf.endswith(('owner.json','owned-process.json')):
   try:r['kernel'][name]=live(api,k,value)
   except OSError as e:r['kernel'][name]=dict(observation_error=str(e),winerror=e.winerror)
print(json.dumps(r,allow_nan=False))
