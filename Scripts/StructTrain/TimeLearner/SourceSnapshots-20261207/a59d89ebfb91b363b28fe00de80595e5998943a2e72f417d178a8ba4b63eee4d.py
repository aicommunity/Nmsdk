from tl_remote_api_20261130 import *
import concurrent.futures
workers={
 'M40':('17','python3','/media/user/Data/TimeLearnerRefactor','readbacks','stockgen-ns-branch-geometry2-m40-20261130'),
 'Jump12':('12','python3','/home/user/Nmsdk-experiments','readbacks','stockgen-ns-classic-geometry2-jump12-20261130'),
 'Win14':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker','jobs','win14-nsgen-platform-and-cap32-20261130-r2'),
 'Win8':('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker','controls','branchns-psi10-m40-win8-diagnostic-recognition-20261130'),
 'Elder':('11','python3','/home/user/timelearner-refactor','readbacks','Elder-closed-quota-six-full-primary-audit-20261130-r3'),
 'Worker4':('4','python3','/home/user/Nmsdk-experiments','readbacks','M40-BranchRsPSI25-complete-Train-replay4-20261130')}
def collect(k,x):
 ip,py,base,folder,job=x
 s='from pathlib import Path\nimport json\nO=Path('+repr(base)+')/'+repr(folder)+'/'+repr(job)+'\nr={n:json.loads((O/n).read_bytes())for n in [\"owner.json\",\"terminal.json\",\"controller-terminal.json\",\"failure.json\",\"progress.json\"]if(O/n).is_file()}\nprint(json.dumps(r))\n'
 try:return k,remote('continued-'+k+'-current',ip,s,py=py)
 except Exception as e:return k,dict(error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as e:
 for k,r in e.map(lambda kv:collect(*kv),workers.items()):
  print(k,json.dumps({a:b for a,b in r.items()if a!='controller-terminal.json'})[:2600]);
  if 'controller-terminal.json'in r:print(k,'controller_completed',r['controller-terminal.json'].get('execution'),[(s['phase'],s.get('terminal',{}).get('counts'))for s in r['controller-terminal.json'].get('stages',[])])
