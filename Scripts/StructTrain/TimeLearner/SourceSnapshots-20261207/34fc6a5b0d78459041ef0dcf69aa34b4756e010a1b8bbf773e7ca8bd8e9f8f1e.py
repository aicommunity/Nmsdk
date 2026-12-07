from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys,subprocess,importlib.util
B=Path('/media/user/Data/TimeLearnerRefactor');j='COn-frozen-Test-Soma-LT-gallery-17-20261130';O=B/'readbacks'/j;r=dict(python=sys.version,matplotlib_spec=str(importlib.util.find_spec('matplotlib')),user_libs=[str(p)for p in Path('/home/user/.local/lib').glob('python*/site-packages')],journal=subprocess.check_output(['journalctl','--user','-u','timelearner-'+j+'.service','--no-pager','-n','14','-o','cat'],text=True))
if(O/'failure.json').is_file():r['failure']=json.loads((O/'failure.json').read_bytes())
print(json.dumps(r))
'''
r=remote('COn-M40-gallery-initial-failure','17',s);print(json.dumps(r)[-2800:])
