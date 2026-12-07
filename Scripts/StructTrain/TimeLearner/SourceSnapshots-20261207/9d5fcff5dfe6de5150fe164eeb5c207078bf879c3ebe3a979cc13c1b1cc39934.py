from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='stockpsi10-ns-branch-m40-20261130';O=B/'readbacks'/j;C=B/'readbacks'/(j+'-controller');r={}
for name,p in [('controller',C/'process/contained'),*[(x,O/x/'process/contained')for x in ['preflight','factor-preflight','train']]]:
 if(p/'request.json').is_file():r[name]=inspect(p)
for n in ['terminal.json','failure.json','preflight-accepted.json']:
 if(O/n).is_file():r[n]=json.loads((O/n).read_bytes())
print(json.dumps(r))
'''
r=remote('m40-branch12-current','17',s);print(json.dumps(r)[:4500])
