from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
C=Path('C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap32-robustness-win14-20261130-r2');out={}
for n in ['progress.json','failure.json','terminal.json']:
 if(C/n).exists():
  q=json.loads((C/n).read_bytes());out[n]={k:v for k,v in q.items()if k not in('stages','comparisons')}
print(json.dumps(out))
'''
print(remote('Win14-cap32-r2-first-status','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))
