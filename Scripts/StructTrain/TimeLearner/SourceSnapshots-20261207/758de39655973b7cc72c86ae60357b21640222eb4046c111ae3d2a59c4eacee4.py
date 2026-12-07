from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-delay-connected-fixture-native-win-ax3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();op=b/'archive-transfers/Delay-complete-proof-ax44';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearnerArchive-Delay-proof-ax44'),files={},live={})
for leaf in('owner.json','progress.json','archive-result.json','archive-exception.json','terminal.json','exception.json','process-result.json','process/owned-process.json','process/result.json'):
 p=op/leaf
 if p.is_file()and p.stat().st_size<128000:
  value=json.loads(p.read_bytes());r['files'][leaf]=value
  if leaf.endswith(('owner.json','owned-process.json')):r['live'][leaf]=live(api,k,value)
for leaf in('package/primary.tar.xz','package/bundle.json'):
 p=op/leaf
 if p.is_file():r[leaf]=dict(bytes=p.stat().st_size)
print(json.dumps(r,allow_nan=False))
