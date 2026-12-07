from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-delay-connected-fixture-native-win-ax3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-delay-fixture-closed-audit-native18-queue-ax40';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={},tasks={},kernel={})
for name in('TimeLearnerQueue-delay-fixture-native18-ax40','TimeLearner-windows-delay-fixture-closed-build-audit-ax40','TimeLearner-windows-delay-fixture-native18-ax40'):
 try:r['tasks'][name]=task(name)
 except Exception as e:r['tasks'][name]=dict(observation_error=str(e))
for root,leaves in[(c,['owner.json','state.json','terminal.json','exception.json']),(b/'jobs/windows-delay-fixture-closed-build-audit-ax40',['terminal.json','exception.json']),(b/'jobs/windows-delay-fixture-native18-ax40',['terminal.json','exception.json','gate-result.json','native-gate/process/owned-process.json','native-gate/process/result.json'])]:
 for leaf in leaves:
  p=root/leaf
  if p.is_file()and p.stat().st_size<128000:
   v=json.loads(p.read_bytes());name=str(p.relative_to(b));r['files'][name]=v
   if leaf.endswith(('owner.json','owned-process.json')):r['kernel'][name]=live(api,k,v)
print(json.dumps(r,allow_nan=False))
