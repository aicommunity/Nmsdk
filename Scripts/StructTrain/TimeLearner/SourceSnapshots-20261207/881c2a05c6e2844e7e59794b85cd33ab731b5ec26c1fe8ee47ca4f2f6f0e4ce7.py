from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');parent=b/'controls/Classic-candidate-cap-pair-dp17';c=b/'controls/classic-n0-length4-cap8-dp17';job=b/'jobs/classic-n0-length4-cap8-dp17';r={'code':{},'audit_paths':[]}
for p in(parent/'worker.py',parent/'audit.py'):
 r['code'][p.name]=p.read_text(encoding='utf-8')[:16000]
for root in(parent,c,job):
 for p in root.rglob('*audit*'):
  r['audit_paths'].append(dict(path=str(p),file=p.is_file(),bytes=p.stat().st_size if p.is_file()else None))
print(json.dumps(r))
