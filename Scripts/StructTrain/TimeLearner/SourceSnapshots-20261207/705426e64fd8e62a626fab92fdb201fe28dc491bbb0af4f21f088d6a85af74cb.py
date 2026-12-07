from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-two-sweep-recognition-at29-baseline-inputs')
r=dict(files=[dict(name=p.name,bytes=p.stat().st_size)for p in b.iterdir()if p.is_file()])
for p in b.iterdir():
 if p.is_file()and p.suffix=='.json'and p.stat().st_size<128*1024:
  v=json.loads(p.read_bytes())
  if v.get('kind')=='timelearner_checked_file_source_job':r['original_job']=v['job'];r['envelope_path']=str(p)
print(json.dumps(r))
