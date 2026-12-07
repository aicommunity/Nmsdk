from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
O=Path('/home/user/timelearner-refactor/readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130');print(json.dumps(dict(exists=O.exists(),files=[p.name for p in O.iterdir()]if O.exists()else [],records={n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json','candidate-Classic-Rs-baseline-result.json']if(O/n).is_file()})))
"""
print(json.dumps(remote('Elder-pair-actual-first-state','11',s))[:4000])
