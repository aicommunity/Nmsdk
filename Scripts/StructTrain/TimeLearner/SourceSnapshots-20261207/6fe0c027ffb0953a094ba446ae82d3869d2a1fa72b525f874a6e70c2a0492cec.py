from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-two-sweep-recognition-at29/baseline';s=json.loads((c/'specification.json').read_bytes());out=Path(s['output']);r=dict(files={})
for leaf in ['process-result.json','terminal.json','exception.json']:
 p=out/leaf
 if p.is_file():
  v=json.loads(p.read_bytes());r['files'][leaf]={k:v.get(k)for k in ['execution','returncode','wall_seconds','reason','validity','all_processes_closed','mapping_error','runtime_provenance','maximum_memory_bytes','peak_memory_bytes','native_process_completed']}
for p in (out/'process').rglob('stderr.log'):
 with p.open('rb')as f:f.seek(max(0,p.stat().st_size-1400));r[str(p.relative_to(out))]=f.read().decode(errors='replace')
p=Path(s['inputs'])/'native-job-source.json';r['native_job_source']=json.loads(p.read_bytes())
r['source_audit_fields']=list(json.loads((c/'source-audit.json').read_bytes()))
print(json.dumps(r))
