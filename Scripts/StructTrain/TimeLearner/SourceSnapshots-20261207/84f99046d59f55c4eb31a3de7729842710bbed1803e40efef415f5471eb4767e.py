from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import context,task
p=b/'controls/windows-two-sweep-recognition-aq7/request.json';v=json.loads(p.read_bytes());print(json.dumps(dict(request=v,context_keys=list(context(p)),tasks={n:task('TimeLearner-'+n)for n in ('windows-branch-count-two-sweeps-g2','windows-two-sweep-primary-audit-ad4','windows-two-sweep-recognition-aq7')}),allow_nan=False))
