from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/ClassicRs-baseline-short-rotations0-2-full-primary-20261130';print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('M40-Rs-short-rotations0-2-primary-archive-final','17',s))[:4500])
