from pathlib import Path
import sys,json,datetime
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'artifact-controls/original-Branch-g2-full-primary-df8'
r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'task':task('TimeLearnerArchive-OriginalBranchG2Full-df8'),'records':{}}
for leaf in ['supervisor-owner.json','source-inventory.json','original-state-envelope-scalars.json','process-result.json','supervisor-terminal.json','supervisor-exception.json','terminal.json','exception.json','archive-process/owned-process.json','archive-process/limits-before-exec.json']:
 p=c/leaf
 if p.is_file()and p.stat().st_size<64000:
  v=json.loads(p.read_bytes());r['records'][leaf]=v
  if leaf in ['supervisor-owner.json','archive-process/owned-process.json']:r[leaf+'_live']=live(api,k,v)
root=b/'artifact-staging/original-Branch-g2-full-primary-df8/package'
r['staging']=[{'name':p.name,'bytes':p.stat().st_size}for p in root.iterdir()if p.is_file()]if root.is_dir()else[]
print(json.dumps(r))
