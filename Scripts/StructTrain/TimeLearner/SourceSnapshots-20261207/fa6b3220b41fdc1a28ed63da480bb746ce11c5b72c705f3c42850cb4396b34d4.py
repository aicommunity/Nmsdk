from pathlib import Path
import json,sys,ctypes as C
b=Path('C:/Projects/TimeLearnerWorker');a=b/'source-audited-response-timing-win-ar3';sys.path.insert(0,str(a));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r={}
for p in [b/'controls/windows-audited-response-timing-validation-ar4',b/'jobs/windows-audited-response-timing-validation-ar4',b/'fixtures/recorded-eight-report-guards-ar4']:
 r[str(p)]=dict(exists=p.exists(),entries=[x.name for x in p.iterdir()]if p.exists()else[])
owner=json.loads((b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json').read_bytes());r['original_native_live']=live(api,k,owner)
print(json.dumps(r))
