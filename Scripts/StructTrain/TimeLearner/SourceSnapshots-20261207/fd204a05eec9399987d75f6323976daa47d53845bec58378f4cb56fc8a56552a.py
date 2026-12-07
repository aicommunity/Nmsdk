from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Train-Test-SDK-independent-replay4-20261130');r={}
for n in ['terminal.json','failure.json','result.json']:
 if(O/n).exists():
  q=json.loads((O/n).read_bytes());r[n]={k:v for k,v in q.items()if k not in('cases','receipt')}
print(json.dumps(r))
'''
print(remote('Jump12-independent-replay4-current','4',s))
