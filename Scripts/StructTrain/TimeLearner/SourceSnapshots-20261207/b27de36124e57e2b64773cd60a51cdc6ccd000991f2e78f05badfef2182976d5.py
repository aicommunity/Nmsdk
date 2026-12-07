from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-offline-n4-branch-on-a2';job=json.loads((c/'science-job.json').read_bytes());spec=json.loads((c/'specification.json').read_bytes());found=[]
def walk(v,p=''):
 if isinstance(v,dict):
  for k,x in v.items():
   q=p+'.'+k
   if any(t in k.lower() for t in ('norm','budget','maximum','trim','frequency')) and not isinstance(x,(dict,list)):found.append(dict(path=q,value=x))
   walk(x,q)
 elif isinstance(v,list):
  for i,x in enumerate(v):walk(x,p+f'[{i}]')
walk(job);lines=(c/'worker.py').read_text().splitlines();print(json.dumps(dict(specification=spec,job_keys=list(job),configuration_keys=list(job['configuration']),factors=found,relevant_worker_lines=[dict(line=i+1,text=s) for i,s in enumerate(lines) if any(t in s for t in ('preflight','science-train','execute(','maximum_','runtime','source_closure','native_exe'))])) )
