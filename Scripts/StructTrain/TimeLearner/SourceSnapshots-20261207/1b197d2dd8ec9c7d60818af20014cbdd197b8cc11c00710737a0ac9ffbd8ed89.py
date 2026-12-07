from pathlib import Path
from datetime import datetime,timezone
import json,time,hashlib,math
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-two-sweeps-g2/train/native')
files=sorted((p for p in root.glob('raw-trial-*.json')if time.time()-p.stat().st_mtime>2),key=lambda p:p.stat().st_mtime)
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(),rows=[])
for p in files[-2:]:
 raw=p.read_bytes();d=json.loads(raw);assert p.read_bytes()==raw
 row=dict(name=p.name,sha256=hashlib.sha256(raw).hexdigest(),top_keys=list(d),scalars={k:(v if not isinstance(v,float)or math.isfinite(v)else'nonfinite')for k,v in d.items()if v is None or isinstance(v,(str,int,float,bool))},containers={k:dict(type=type(v).__name__,length=len(v),keys=list(v)[:25]if isinstance(v,dict)else None)for k,v in d.items()if isinstance(v,(dict,list))})
 row['prepared']=d['prepared']
 row['requested']={k:d['requested_specification'][k]for k in ('trial_id','sample_id','run_id','stimulus_subset','peak_selection','begin','end')}
 row['observed']={k:d['observation'][k]for k in ('complete','valid','end_reason','reasons','peaks','sample_count')}
 assert len(json.dumps(row['prepared']))<8192 and len(json.dumps(row['observed']))<16384
 result['rows'].append(row)
print(json.dumps(result,allow_nan=False))
