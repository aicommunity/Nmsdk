from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Ctrim-four-native-preflights-M40-20261130-r4';r={}
for n in ['terminal.json','failure.json','declaration-tests-result.json']:
 if(O/n).exists():r[n]=json.loads((O/n).read_bytes())
r['native_manifests']={str(p.relative_to(O)):{k:v for k,v in json.loads(p.read_bytes()).items()if k in('execution','validity','reason')}for p in O.rglob('run-manifest.json')};r['stderr']={str(p.relative_to(O)):p.read_text(errors='replace')[-1200:]for p in O.rglob('stderr.log')if p.stat().st_size};r['unit']=subprocess.run(['systemctl','--user','show','timelearner-Ctrim-four-native-preflights-M40-20261130-r4.service','-p','MainPID','-p','ActiveState'],capture_output=True,text=True).stdout;print(json.dumps(r))
'''
sw=r'''from pathlib import Path
import json
B=Path(BASE);C=B/'controls';r={}
for name in JOBS:
 D=C/name;v={}
 for n in ['terminal.json','failure.json','progress.json']:
  if(D/n).exists():
   x=json.loads((D/n).read_bytes());v[n]={k:w for k,w in x.items()if k not in ('stages','comparisons','observations')};v[n]['completed_stages']=len(x.get('stages',[]))
 r[name]=v
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'C-preflight-r4-closed-status','17',s17):'17',e.submit(remote,'Win8-robustness-progress','8',sw.replace('BASE',repr('D:/Projects/TimeLearnerWorker')).replace('JOBS',repr(['classic-nsgen-robustness-win8-20261130'])),py='C:/Python313/python.exe'):'8',e.submit(remote,'Win14-robustness-progress','14',sw.replace('BASE',repr('C:/Projects/TimeLearnerWorker')).replace('JOBS',repr(['branch-nsgen-cap8-win14-actual-test-20261130','classic-nsgen-cap32-robustness-win14-20261130'])),py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except BaseException as ex:print(fs[f],str(ex))
