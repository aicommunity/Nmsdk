from pathlib import Path
import json,shutil
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-closed-measured-count-primary-audit-i1';s=b/'controls/windows-branch-measured-count-M4-a3'
v=dict(free_bytes=shutil.disk_usage(b).free,control_files=sorted(x.name for x in c.iterdir()))
for label,p in [('terminal',c/'terminal.json'),('source_spec',s/'specification.json'),('source_audit',c/'source-audit.json'),('source_proof',b/'jobs/windows-closed-measured-count-primary-audit-i1/tmp/matched-count-training-audit.json')]:
 if p.exists():
  r=json.loads(p.read_bytes())
  if label=='source_proof':r={k:r.get(k)for k in ('kind','source_package','native','source_package_full_decodes','full_primary_audit','original_outcome_unchanged')}
  v[label]=r
v['source_sizes']={p.name:p.stat().st_size for p in (b/'jobs/windows-branch-measured-count-M4-a3/train/native').glob('train*') if p.is_file()}
print(json.dumps(v))
