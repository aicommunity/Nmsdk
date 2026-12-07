from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'audit11-terminal':('4',r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');j='M40-ClassicNs-PSI10-closed-audit4-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(O/n).is_file()};r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True);print(json.dumps(r))
'''),
 'elder-audit-progress':('11',r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='Elder-closed-quota-six-full-primary-audit-20261130-r3';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json','owner.json']if(O/n).is_file()};r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True);print(json.dumps(r))
'''),
 'win8-archive10-progress':('8',r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');j='branchns-psi25-m40-win8-primary-20261130';C=B/'controls'/j;r={n:json.loads((C/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(C/n).is_file()};print(json.dumps(r))
''','C:/Python313/python.exe'),
 'win14-cold-progress':('14',r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');j='win14-nsgen-platform-and-cap32-20261130-r2';C=B/'controls'/j;r={n:json.loads((C/n).read_bytes())for n in ['controller-terminal.json','failure.json','owner.json','progress.json']if(C/n).is_file()};r['case_admissions']={p.parent.name:json.loads(p.read_bytes())for p in (B/'jobs').glob(j+'*/preflight-accepted.json')};print(json.dumps(r))
''','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 futures={ex.submit(remote,k,*v,timeout=55):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(futures):
  try:r=f.result();print(futures[f],json.dumps(r)[:2600])
  except Exception as e:print(str(e))
