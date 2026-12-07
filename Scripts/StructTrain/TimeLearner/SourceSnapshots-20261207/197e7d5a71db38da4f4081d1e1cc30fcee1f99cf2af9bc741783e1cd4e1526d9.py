from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys,shutil,os
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Win14-NsGen-cap32-33conditions-independent-reader4-20261130';sys.path.insert(0,str(B/'operators/generated-catalogue-capture-20261130'))
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
r=dict(free_bytes=shutil.disk_usage(B).free,cancel_exists=(B/'requests'/O.name/'cancel.request').exists(),restoration=json.loads((O/'restoration.json').read_bytes()),git_repos=len(list((O/'verified-control-Git').iterdir())))
try:r['allocated_bytes']=_allocated_output_bytes(O)
except BaseException as e:r['allocated_error']=dict(type=type(e).__name__,reason=str(e))
print(json.dumps(r))
'''
print(remote('Win14-reader4-guard-diagnosis','4',s))
