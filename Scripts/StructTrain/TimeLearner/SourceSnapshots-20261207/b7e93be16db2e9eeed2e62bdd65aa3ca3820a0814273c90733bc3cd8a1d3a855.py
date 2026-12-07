from pathlib import Path
import datetime,json,sys,shutil
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-two-sweep-recognition-aq7';o=b/'jobs'/c.name;r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name,task=task('TimeLearner-'+c.name),disk_free_bytes=shutil.disk_usage(b).free)
for leaf in ('queue-owner.json','queue-state.json'):
 p=c/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
if 'queue-owner.json'in r:r['queue_kernel_live']=live(api,k,r['queue-owner.json'])
for leaf in ('terminal.json','exception.json'):
 p=o/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
r['phases_started']=[p.name for p in o.iterdir()if p.is_dir()]
native=json.loads((b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json').read_bytes());r['original_native_live']=live(api,k,native);r['raw_trials']=sum(1 for _ in (b/'jobs/windows-branch-count-two-sweeps-g2/train/native').glob('raw-trial-*.json'))
primary=json.loads((b/'controls/windows-two-sweep-primary-audit-ad4/queue-owner.json').read_bytes());r['original_primary_owner_live']=live(api,k,primary)
print(json.dumps(r,allow_nan=False))
