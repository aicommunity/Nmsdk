import sys,os,json,subprocess
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,subprocess
from pathlib import Path
P=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2');C=P/'requests/m40-h1-linux-sdk-20261203-r2'
r=dict(projection=json.loads((C/'root-projection.json').read_bytes()),size=subprocess.check_output(['du','-sk',str(P/'source'),str(P/'build'),str(P/'runtime'),str(P/'logs')],text=True))
print(json.dumps(r))
'''
r=remote('previous-root-SDK-projection-20261204','17',s,timeout=45);(T/'tl-previous-full-SDK-control-20261204/root-projection.json').write_text(json.dumps(r['projection'],indent=2),'utf8')
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');lines=subprocess.check_output(['git','-C',str(R),'ls-tree','HEAD','Bin','Rdk','Libraries/'],text=True)
print(json.dumps(dict(old_SDK_sizes=r['size'],root_projection_files=r['projection']['selected_files'],root_projection_prefixes=len(r['projection']['prefixes']),current_root_gitlinks=lines)))
