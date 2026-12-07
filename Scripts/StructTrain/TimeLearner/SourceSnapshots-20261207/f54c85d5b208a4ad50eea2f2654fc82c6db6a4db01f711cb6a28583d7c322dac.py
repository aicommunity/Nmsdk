from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-m4-a2');out={}
for phase in ('preflight','factor-preflight'):
 root=b/phase
 out[phase+'_native_files']=[dict(path=str(p.relative_to(root)),bytes=p.stat().st_size) for p in sorted((root/'native').glob('*')) if p.is_file()]
 for n in ('process/stdout.log','process/stderr.log','native/error.json','native/execution.json','native/preflight.json'):
  p=root/n
  if p.exists():
   with p.open('rb') as f:f.seek(max(0,p.stat().st_size-6500));out[phase+'/'+n]=f.read().decode(errors='replace')
print(json.dumps(out))
