from tl_remote_api_20261130 import *
import concurrent.futures
specs={
'Win14-new-actual-Test':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap32-win14-actual-test-20261130'),
'Win8-new-actual-Test':('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/branch-nsgen-geometry2-win8-actual-test-20261130'),
'Jump12-pair-audits':('12','python3','/home/user/Nmsdk-experiments/readbacks/Jump12-ClassicNs-baseline-geometry2-pair-full-audit-20261130')}
def f(k,v):
 ip,py,p=v;s='from pathlib import Path\nimport json\nO=Path('+repr(p)+')\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ["terminal.json","failure.json","controller-terminal.json","owner.json","conversion-closed.json","baseline-closed.json","confirmation-closed.json"]if(O/n).is_file()}))\n';return k,remote(k+'-current',ip,s,py=py)
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 for k,v in e.map(lambda kv:f(*kv),specs.items()):print(k,json.dumps(v)[:2600])
