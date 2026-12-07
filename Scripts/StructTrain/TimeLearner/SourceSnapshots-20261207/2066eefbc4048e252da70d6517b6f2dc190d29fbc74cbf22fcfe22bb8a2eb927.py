from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();out=b/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-windows-delay-connected-fixture-native-sdk-build-ax3'),files={})
for leaf in('terminal.json','exception.json','build-result.json','build-process/owned-process.json','build-process/result.json'):
 p=out/leaf
 if p.is_file():
  v=json.loads(p.read_bytes());r['files'][leaf]=v
  if leaf.endswith('owned-process.json'):r['main_handle_live']=live(api,k,v)
for leaf in('build-process/stdout.log','build-process/stderr.log'):
 p=out/leaf
 if p.is_file():
  with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2000));tail=f.read().decode(errors='replace')
  r[leaf]=dict(bytes=p.stat().st_size,tail=tail)
print(json.dumps(r,allow_nan=False))
