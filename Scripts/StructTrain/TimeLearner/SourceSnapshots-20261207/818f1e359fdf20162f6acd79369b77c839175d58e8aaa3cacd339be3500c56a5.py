from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');j='classicns-gen-m40-win8-diagnostic-recognition-20261130';C=B/'controls'/j;print(json.dumps(dict(source_terminal_exists=(C/'controller-terminal.json').exists(),new_existing_candidates=[p.name for p in (B/'controls').iterdir()if p.is_dir()and('cadence'in p.name.lower()or'nsgen'in p.name.lower()and'foil'in p.name.lower())],source_request=json.loads((C/'request.json').read_bytes())if(C/'request.json').exists()else None)))
'''
v=remote('Win8-Ns-new-foil-and-cadence-inventory','8',s,py='C:/Python313/python.exe');print(json.dumps(v)[:4000])
