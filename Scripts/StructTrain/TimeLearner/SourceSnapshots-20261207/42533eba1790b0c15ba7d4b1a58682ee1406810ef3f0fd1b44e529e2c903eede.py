from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/M40-retire-verified-Rs-short-pair-working-copies-20261130';print(json.dumps(dict(free_gib=shutil.disk_usage(B).free/1024**3,results={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()})))
'''
print(json.dumps(remote('M40-retire-short-pair-fresh-result','17',s))[:3500])
