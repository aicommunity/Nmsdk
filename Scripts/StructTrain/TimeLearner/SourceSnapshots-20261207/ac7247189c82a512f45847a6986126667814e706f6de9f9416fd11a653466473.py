from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-delay-candidate-native-win-av3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();out=b/'jobs/windows-delay-candidate-native132-av26';c=b/'controls/windows-delay-closed-audit-native132-queue-av26';r=dict(task=task('TimeLearner-windows-delay-candidate-native132-av26'),files={},public_log_tails={})
for root,leaves in [(out,('terminal.json','exception.json','gate-result.json','native-gate/process/result.json','native-gate/process/owned-process.json')),(c,('terminal.json','exception.json','state.json'))]:
 for leaf in leaves:
  p=root/leaf
  if p.is_file()and p.stat().st_size<300000:
   v=json.loads(p.read_bytes());name=p.relative_to(b).as_posix();r['files'][name]=v
   if leaf.endswith('owned-process.json'):r['native_handle_live']=live(api,k,v)
for leaf in ('native-gate/process/stdout.log','native-gate/process/stderr.log'):
 p=out/leaf
 if p.is_file():
  with p.open('rb')as f:f.seek(max(0,p.stat().st_size-3500));tail=f.read().decode(errors='replace')
  r['public_log_tails'][leaf]=dict(bytes=p.stat().st_size,tail=tail)
print(json.dumps(r,allow_nan=False))
