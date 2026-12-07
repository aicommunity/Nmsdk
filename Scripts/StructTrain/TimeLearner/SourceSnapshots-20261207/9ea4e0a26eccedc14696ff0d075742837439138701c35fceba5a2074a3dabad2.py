from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-m4-a3/train/native');files=sorted(b.glob('raw-trial-*.json'),key=lambda p:int(p.stem.rsplit('-',1)[1]));out=dict(raw_trial_files_present=len(files),other_native_files=[dict(name=p.name,bytes=p.stat().st_size) for p in b.iterdir() if p.is_file() and not p.name.startswith('raw-trial-')][:30])
rows=[]
for p in files[-4:-1]:
 if p.stat().st_size>65536:continue
 v=json.loads(p.read_bytes());rows.append(dict(name=p.name,keys=list(v),values={k:x for k,x in v.items() if k not in ('samples','trace','history')}))
out['recent_completed_metadata']=rows;print(json.dumps(out))
