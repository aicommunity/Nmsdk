from pathlib import Path
import json,traceback
try:
 p=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-m4-a3/train/native/train_stopped_summary.json');v=json.loads(p.read_bytes())
 out=dict(file=str(p),bytes=p.stat().st_size,keys=list(v),shape={})
 for k,a in v.items():
  if isinstance(a,list):out['shape'][k]=dict(type='list',count=len(a),last_keys=list(a[-1]) if a and isinstance(a[-1],dict) else None)
  elif isinstance(a,dict):out['shape'][k]=dict(type='dict',keys=list(a))
  elif isinstance(a,(int,float,bool)) or a is None or isinstance(a,str) and len(a)<200:out['shape'][k]=a
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
