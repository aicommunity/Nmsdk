from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'win14-queue-current':('14',r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');j='win14-nsgen-platform-and-cap32-20261130-r2';O=B/'jobs'/j;r={n:json.loads((O/n).read_bytes())for n in ['owner.json','terminal.json','failure.json','progress.json','controller-terminal.json']if(O/n).is_file()};r['closed_cases']={}
for topology in ['classic','branch']:
 for cap in [8,32]:
  p=B/'jobs'/(j+'-'+topology+'-cap'+str(cap))
  if(p/'terminal.json').is_file():r['closed_cases'][p.name]=json.loads((p/'terminal.json').read_bytes())
print(json.dumps(r))
''','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),
 'win8-classic11-phase':('8',r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');j='classicns-psi10-m40-win8-diagnostic-recognition-20261130';O=B/'controls'/j;r={n:json.loads((O/n).read_bytes())for n in ['owner.json','controller-terminal.json','failure.json','conversion-closed.json','baseline-closed.json','confirmation-closed.json','frozen-test-closed.json']if(O/n).is_file()};print(json.dumps(r))
''','C:/Python313/python.exe'),
 'worker4-gallery10-current':('4',r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');j='M40-BranchNsPSI25-independent-Soma-LT-gallery4-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['owner.json','terminal.json','failure.json']if(O/n).is_file()};print(json.dumps(r))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 futures={ex.submit(remote,k,*v):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(futures):
  try:r=f.result();print(futures[f],json.dumps(r)[:3000])
  except Exception as e:print(str(e))
