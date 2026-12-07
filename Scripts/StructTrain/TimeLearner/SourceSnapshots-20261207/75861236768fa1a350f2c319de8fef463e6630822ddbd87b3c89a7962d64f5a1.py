from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-json-carrier-a1';out={'exists':r.exists()}
for n in ('terminal.json','exception.json','process-result.json','validation/result.json','tmp/compact-native-source/manifest.json'):
 p=r/n
 if p.exists():
  v=json.loads(p.read_bytes());out[n]={k:v[k] for k in ('carrier_checks_passed','reason','traceback','execution','all_processes_closed','assertion_status','executed_tests','records','expected_package_sha256','expected_model_revision') if k in v}
print(json.dumps(out))
