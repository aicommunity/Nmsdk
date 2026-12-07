from tl_remote_api_20261130 import *
import concurrent.futures
specs={
'Win14-full-audits-r2':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/controls/Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2'),
'Win8-policy-audits':('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/M40-geometry2-Branch-and-roundrobin-Classic-full-audit-Win8-20261130'),
'Worker4-original-Ns-replay':('4','python3','/home/user/Nmsdk-experiments/readbacks/M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130')}
def f(k,v):
 ip,py,p=v;s='from pathlib import Path\nimport json\nO=Path('+repr(p)+')\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ["terminal.json","failure.json","owner.json","rejected-waveform-publication-recovery.json"]if(O/n).is_file()}))\n';r=remote(k+'-current',ip,s,py=py);return k,r
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 for k,v in e.map(lambda kv:f(*kv),specs.items()):print(k,json.dumps(v)[:2000])
