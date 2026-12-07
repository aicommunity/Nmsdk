from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-two-sweep-recognition-worker-win-aq6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task,_kernel,live
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-windows-two-sweep-recognition-at29'),files={},kernel={});api,k=_kernel()
for leaf in ('jobs/windows-two-sweep-recognition-at29','jobs/windows-two-sweep-recognition-at29-baseline','controls/windows-two-sweep-recognition-at29'):
 root=b/leaf
 for p in root.rglob('*')if root.is_dir()else []:
  if not p.is_file()or '.git'in p.relative_to(root).parts or p.stat().st_size>800000:continue
  name=p.name
  if name in ('exception.json','terminal.json','controller-result.json','process-result.json','result.json','queue-exception.json','owned-process.json','queue-owner.json')or name in ('stderr.log','stdout.log')and p.stat().st_size<16000:
   try:r['files'][p.relative_to(b).as_posix()]=json.loads(p.read_bytes())if p.suffix=='.json'else p.read_text(encoding='utf-8',errors='replace')
   except Exception as e:r['files'][p.relative_to(b).as_posix()]=dict(read_error=str(e))
   if name in ('owned-process.json','queue-owner.json'):
    try:r['kernel'][p.relative_to(b).as_posix()]=live(api,k,r['files'][p.relative_to(b).as_posix()])
    except OSError as e:r['kernel'][p.relative_to(b).as_posix()]=dict(observation_error=str(e),winerror=e.winerror)
print(json.dumps(r,allow_nan=False))
