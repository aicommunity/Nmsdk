from pathlib import Path
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');name='windows-frozen-study-preparation-validation-a1';c=b/'controls'/name;o=b/'jobs'/name;out=dict(job=name)
 for n in ('terminal.json','exception.json','process-result.json'):
  if (c/n).exists():out[n]=json.loads((c/n).read_bytes())
 for n in ('owned-process.json','result.json'):
  if (c/'process'/n).exists():out['process/'+n]=json.loads((c/'process'/n).read_bytes())
 p=o/'validation/result.json'
 if p.exists():out['validation']=json.loads(p.read_bytes())
 p=o/'validation/unittest.log'
 if p.exists():out['test_log_tail']=p.read_bytes()[-8000:].decode(errors='replace')
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
