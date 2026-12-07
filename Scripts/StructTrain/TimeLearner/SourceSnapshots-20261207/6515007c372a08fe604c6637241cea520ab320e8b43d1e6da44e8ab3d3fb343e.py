from pathlib import Path
import json,datetime
b=Path('C:/Projects/TimeLearnerWorker')
c=b/'controls/windows-two-sweep-recognition-at29/baseline/specification.json'
e=b/'jobs/windows-two-sweep-recognition-at29-baseline-inputs/native-job-source.json'
r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'specification':json.loads(c.read_bytes()),'envelope':json.loads(e.read_bytes())}
r['frozen_runtime']=json.loads((b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json').read_bytes())
print(json.dumps(r))
