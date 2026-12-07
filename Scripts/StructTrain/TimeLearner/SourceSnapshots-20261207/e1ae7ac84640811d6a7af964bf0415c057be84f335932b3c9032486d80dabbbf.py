from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,datetime,hashlib
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test';S=B/'jobs'/C.name
rt=json.loads((C/'runtime.json').read_bytes());job=json.loads((S/'native/job.json').read_bytes())
record=lambda p:dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),runtime={k:rt.get(k)for k in ['windows_backend','windows_source_root','executable','runtime_fingerprint']},job=dict(kind=job.get('kind'),schema_version=job['schema_version'],keys=list(job),configuration_keys=list(job.get('configuration',{})),job_source=record(S/'native/job.json')),retained_result=json.loads((S/'process/result.json').read_bytes()),limits=json.loads((S/'process/limits-after.json').read_bytes()),terminal=json.loads((S/'terminal.json').read_bytes()))))
'''
print(json.dumps(remote('Win14-benchmark-source-contract-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),ensure_ascii=False))
