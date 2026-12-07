from pathlib import Path
import json
base=Path('C:/Projects/TimeLearnerWorker');root=base/'jobs/windows-branch-count-m4-a3/train/native'
files=sorted(root.glob('raw-trial-*.json'),key=lambda p:int(p.stem.removeprefix('raw-trial-')));out=[]
def compact(v,depth=0):
 if isinstance(v,dict):return {k:compact(x,depth+1) for k,x in v.items() if k not in ('samples','primary_samples','trace_samples') and (depth<3 or not isinstance(x,(dict,list)))}
 if isinstance(v,list):return v if len(v)<=8 and not any(isinstance(x,(dict,list)) for x in v) else dict(array_length=len(v),first_keys=list(v[0]) if v and isinstance(v[0],dict) else None)
 return v
for p in [files[0],*files[-5:-2]] if len(files)>=6 else []:
 size=p.stat().st_size;assert size<32*1024**2
 try:v=json.loads(p.read_bytes())
 except json.JSONDecodeError:continue
 assert p.stat().st_size==size
 out.append(dict(file=p.name,bytes=size,metadata=compact(v)))
print(json.dumps(dict(raw_file_count=len(files),closed_earlier_packets=out,training_terminal_not_inferred=True)))
