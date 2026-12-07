from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Train-Test-SDK-independent-replay4-20261130-r2');r={}
for n in ['terminal.json','failure.json','result.json']:
 if(O/n).exists():
  x=json.loads((O/n).read_bytes());r[n]={k:v for k,v in x.items()if k not in ('cases','receipt')}
r['audits']=[p.name for p in O.glob('*-audit.json')];print(json.dumps(r))
'''
sw=r'''from pathlib import Path
import json
B=Path(BASE);C=B/'controls'/JOB;r={}
for n in ['terminal.json','failure.json','progress.json']:
 if(C/n).exists():
  x=json.loads((C/n).read_bytes());r[n]={k:v for k,v in x.items()if k not in('stages','comparisons','previous_owned_closure')}
r['closed_conditions']=len(list(C.glob('*-closed.json')));print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'replay4-r2-progress','4',s4):'4',e.submit(remote,'Win14-cap32-r3-progress','14',sw.replace('BASE',repr('C:/Projects/TimeLearnerWorker')).replace('JOB',repr('classic-nsgen-cap32-robustness-win14-20261130-r3')),py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14',e.submit(remote,'Win8-NsGen-robustness-progress2','8',sw.replace('BASE',repr('D:/Projects/TimeLearnerWorker')).replace('JOB',repr('classic-nsgen-robustness-win8-20261130')),py='C:/Python313/python.exe'):'8'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:4500])
  except BaseException as ex:print(fs[f],str(ex))
