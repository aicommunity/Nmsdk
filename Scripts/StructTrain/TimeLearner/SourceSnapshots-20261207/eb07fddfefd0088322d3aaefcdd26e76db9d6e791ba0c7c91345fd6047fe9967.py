from tl_remote_api_20261130 import *
import concurrent.futures
specs={
'Elder-pair':('11','python3','/home/user/timelearner-refactor/readbacks/Elder-quota-Classic-Rs-pair-native-conversion-20261130'),
'M40-RR':('17','python3','/media/user/Data/TimeLearnerRefactor/readbacks/stockgen-ns-classic-roundrobin1-m40-20261130'),
'Jump12-baseline':('12','python3','/home/user/Nmsdk-experiments/readbacks/stockgen-ns-classic-baseline-jump12-20261130'),
'Win14-cap32':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/jobs/win14-nsgen-platform-and-cap32-20261130-r2'),
'Win8-archive12':('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/branchns-psi10-m40-win8-primary-20261130'),
'Worker4-rejections':('4','python3','/home/user/Nmsdk-experiments/readbacks/Matched-Ns-six-rejected-candidates-analysis4-20261130')}
def run(k,v):
 ip,py,p=v;s='from pathlib import Path\nimport json\nO=Path('+repr(p)+')\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ["terminal.json","controller-terminal.json","failure.json","exception.json","progress.json","preflight-accepted.json","owner.json"]if(O/n).is_file()}))\n';r=remote(k+'-current',ip,s,py=py);return k,r
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as e:
 for k,r in e.map(lambda kv:run(*kv),specs.items()):print(k,json.dumps({a:b for a,b in r.items()if a!='owner.json'})[:1700])
