from pathlib import Path
import hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/Classic-cap24-after-cap8-audit-dx29'
q=json.loads((c/'request.json').read_bytes());p=Path(q['audit_source']['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==q['audit_source']['sha256']
print(json.dumps(dict(audit_source=p.read_text(),cap8_native_execution=json.loads((b/'jobs/classic-n0-length4-cap8-dp17/train/native/execution.json').read_bytes()),cap24_native_execution_exists=(b/'jobs/classic-n0-length4-cap24-dp17/train/native/execution.json').exists())))
