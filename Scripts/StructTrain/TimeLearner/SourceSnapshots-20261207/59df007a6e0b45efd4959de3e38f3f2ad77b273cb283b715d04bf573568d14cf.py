from tl_remote_api_20261130 import *
import concurrent.futures
specs={
'Elder':('11','python3','/home/user/timelearner-refactor/readbacks/Elder-portable-Pulse0d-SDK-prepare-20261130'),
'M40':('17','python3','/media/user/Data/TimeLearnerRefactor/readbacks/stockgen-ns-branch-geometry2-m40-20261130'),
'Jump12':('12','python3','/home/user/Nmsdk-experiments/readbacks/stockgen-ns-classic-geometry2-jump12-20261130'),
'Win8':('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/branchns-psi10-m40-win8-diagnostic-recognition-20261130')}
def f(k,v):
 ip,py,p=v;s='from pathlib import Path\nimport json\nO=Path('+repr(p)+')\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in [\"terminal.json\",\"controller-terminal.json\",\"failure.json\",\"owner.json\"]if(O/n).is_file()}))\n';r=remote('resumed-'+k+'-current',ip,s,py=py);return k,r
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 for k,r in e.map(lambda kv:f(*kv),specs.items()):
  print(k,json.dumps({a:b for a,b in r.items()if a!='controller-terminal.json'})[:3300])
  if 'controller-terminal.json'in r:print(k,[(x['phase'],x['terminal'].get('counts'))for x in r['controller-terminal.json']['stages']])
