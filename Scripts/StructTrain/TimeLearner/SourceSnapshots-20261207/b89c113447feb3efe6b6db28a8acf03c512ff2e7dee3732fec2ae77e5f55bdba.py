from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Win14-NsGen-cap32-33conditions-independent-reader4-20261130';r=json.loads((O/'failure.json').read_bytes());print(json.dumps(r))
'''
r=remote('Win14-33-independent-reader4-failure','4',s);print(json.dumps(r)[-3200:])
