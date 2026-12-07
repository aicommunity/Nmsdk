from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-robustness-win8-20261130';print(json.dumps({n:json.loads((C/n).read_bytes())for n in ['failure.json','repeat-result.json','progress.json','terminal.json']if(C/n).exists()}))
'''
r=remote('Win8-NsGen-robustness-first-phase','8',s,py='C:/Python313/python.exe');print({n:dict(execution=v.get('execution'),reason=v.get('reason'),counts=v.get('counts'),progress=v.get('running_study'))for n,v in r.items()})
