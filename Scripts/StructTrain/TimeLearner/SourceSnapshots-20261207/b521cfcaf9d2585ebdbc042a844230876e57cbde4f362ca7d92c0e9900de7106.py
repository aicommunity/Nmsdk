from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/ClassicRs-candidate-fourth-reset-Soma-LT-report-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('Rs-candidate-fourth-figures-current12','12',s))[:2700])
