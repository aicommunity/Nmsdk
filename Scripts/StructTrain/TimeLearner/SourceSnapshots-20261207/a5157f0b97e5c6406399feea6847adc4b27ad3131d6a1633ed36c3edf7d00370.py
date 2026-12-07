from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();op=b/'source-preparations/delay-candidate-native-win-av3';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tasks={},files={},kernel={})
for name in('TimeLearnerPrepare-delay-candidate-native-win-av3','TimeLearner-windows-delay-candidate-native-sdk-build-av3'):
 try:r['tasks'][name]=task(name)
 except Exception as e:r['tasks'][name]=dict(observation_error=str(e))
for base in(op,b/'jobs/windows-delay-candidate-native-sdk-build-av3'):
 for leaf in('supervisor-owner.json','preparation-result.json','preparation-error.json','source-prepared.json','build-dispatch.json','terminal.json','exception.json','preparation-process/owned-process.json','preparation-process/result.json','preparation-process/stderr.log','build-result.json','build-process/owned-process.json','build-process/result.json'):
  p=base/leaf
  if not p.is_file()or p.stat().st_size>128000:continue
  v=json.loads(p.read_bytes())if p.suffix=='.json'else p.read_text(errors='replace');name=p.relative_to(b).as_posix();r['files'][name]=v
  if leaf.endswith(('owner.json','owned-process.json')):
   try:r['kernel'][name]=live(api,k,v)
   except OSError as e:r['kernel'][name]=dict(observation_error=str(e),winerror=e.winerror)
print(json.dumps(r,allow_nan=False))
