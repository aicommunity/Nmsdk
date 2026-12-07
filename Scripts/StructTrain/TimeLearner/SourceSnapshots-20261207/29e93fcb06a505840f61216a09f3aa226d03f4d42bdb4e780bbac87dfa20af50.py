from pathlib import Path
import json,sys,hashlib,datetime
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-audited-response-timing-win-ar3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-audited-response-timing-validation-ar14';o=b/'jobs'/c.name;r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name,task=task('TimeLearner-'+c.name))
for leaf in ('terminal.json','exception.json','process-result.json'):
 p=c/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
p=o/'validation/result.json'
if p.is_file():r['validation']=json.loads(p.read_bytes())
p=c/'process/owned-process.json'
if p.is_file():r['unit_kernel_live']=live(api,k,json.loads(p.read_bytes()))
for label,p in [('original_Train',b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json'),('recognition_queue',b/'controls/windows-two-sweep-recognition-aq7/queue-owner.json')]:r[label]=dict(owner=json.loads(p.read_bytes()),kernel_live=live(api,k,json.loads(p.read_bytes())))
print(json.dumps(r,allow_nan=False))
