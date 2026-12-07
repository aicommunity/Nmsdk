from tl_remote_api_20261130 import *
import concurrent.futures
specs={
'Win8-current':('8','C:/Python313/python.exe',"D:/Projects/TimeLearnerWorker",'controls',['branch-nsgen-geometry2-win8-actual-test-20261130']),
'Win14-current':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker','controls',['branch-nsgen-cap32-win14-actual-test-20261130','classic-gen-ns32-pulse-dependence14-20261130']),
'M40-geometry-current':('17','python3','/media/user/Data/TimeLearnerRefactor','readbacks',['stockgen-ns-classic-geometry2-m40-20261130']),
'Jump12-current':('12','python3','/home/user/Nmsdk-experiments','readbacks',['jump12-gen-ns-pair-test-20261130']),
'Elder-current':('11','python3','/home/user/timelearner-refactor','readbacks',['Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4'])}
def go(k,v):
 ip,py,b,sub,names=v
 s='''from pathlib import Path
import json
B=Path(BASE);r={}
for name in NAMES:
 O=B/SUB/name;r[name]={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json','result.json','waiting.json','repeat-result.json','third-pulse-prepared.json','owner.json']if(O/n).is_file()}
 for root in [B/'jobs',B/'readbacks']:
  if not root.is_dir():continue
  for p in root.glob(name+'*/terminal.json'):
   r[name][str(p.relative_to(B))]=json.loads(p.read_bytes())
print(json.dumps(r))
'''.replace('BASE',repr(b)).replace('SUB',repr(sub)).replace('NAMES',repr(names))
 return k,remote('active-cycle-'+k,ip,s,py=py)
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as e:
 for k,r in e.map(lambda kv:go(*kv),specs.items()):print(k,json.dumps(r)[:10500])
