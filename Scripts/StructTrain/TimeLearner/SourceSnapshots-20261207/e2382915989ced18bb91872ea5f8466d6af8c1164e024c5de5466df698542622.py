from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');j='classic-rs-capacitance-matched-cold-pair-win8-20261130-r3';C=B/'controls'/j;O=B/'jobs'/j;out={}
for p in [C/'failure.json',C/'progress.json',O/'capacitance-declaration-tests.json',O/'C-On/cold-start-accepted.json']:
 if p.is_file():out[str(p.relative_to(B))]={k:v for k,v in json.loads(p.read_bytes()).items()if k!='log'}
print(json.dumps(out))
'''
print(json.dumps(remote('Win8-Rs-COn-r3-current','8',s,py='C:/Python313/python.exe'))[:3900])
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/ClassicRs-candidate-fourth-reset-full-primary-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('Rs-candidate-fourth-archive-current12','12',s))[:2600])
