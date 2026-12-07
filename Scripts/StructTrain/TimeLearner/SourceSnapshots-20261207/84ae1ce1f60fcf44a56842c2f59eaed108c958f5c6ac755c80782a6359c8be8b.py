from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');j='Rs-baseline-short-target-first-last-order-analysis-m40-20261130';O=B/'readbacks'/j;v={}
for name in ['terminal.json','failure.json','report.json']:
 p=O/name
 if p.is_file():v[name]=json.loads(p.read_bytes())
print(json.dumps(v))
'''
print(json.dumps(remote('Rs-baseline-two-rotation-analysis-readback17','17',s))[:6500])
