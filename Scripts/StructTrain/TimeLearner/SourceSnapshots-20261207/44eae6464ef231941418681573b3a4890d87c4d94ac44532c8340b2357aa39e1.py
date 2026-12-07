from pathlib import Path
import json
p=Path('C:/Projects/TimeLearnerWorker/controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json');r=json.loads(p.read_bytes());print(json.dumps(dict(build_flags=r.get('build_flags'),runtime_fingerprint=r.get('runtime_fingerprint'))))
