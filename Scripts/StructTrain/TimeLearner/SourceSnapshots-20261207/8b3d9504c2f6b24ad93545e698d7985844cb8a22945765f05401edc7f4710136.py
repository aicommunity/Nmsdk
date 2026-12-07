from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Train-Test-SDK-independent-replay4-20261130');out={}
for n in ['terminal.json','failure.json','result.json']:
 if(O/n).exists():
  v=json.loads((O/n).read_bytes());out[n]={k:x for k,x in v.items()if k not in('cases','receipt')}
out['completed_audits']=[p.name for p in O.glob('*-audit.json')];print(json.dumps(out))
'''
s14=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-cap32-robustness-win14-20261130-r2';out={}
for n in ['terminal.json','failure.json','progress.json']:
 if(C/n).exists():
  v=json.loads((C/n).read_bytes());out[n]={k:x for k,x in v.items()if k not in('stages','comparisons')}
name='classic-nsgen-cap32-robustness-win14-20261130-r2-new-foils';O=B/'jobs'/name
for n in ['terminal.json','exception.json']:
 if(O/n).exists():out['study-'+n]=json.loads((O/n).read_bytes())
for p in O.glob('**/stderr.log'):
 if p.stat().st_size:out[str(p.relative_to(O))]=p.read_text(errors='replace')[-1200:]
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Win14-cap32-r2-stopped-diagnosis','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14',e.submit(remote,'Jump12-independent-replay4-terminal-diagnosis','4',s4):'4'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:8500])
  except BaseException as ex:print(fs[f],str(ex))
