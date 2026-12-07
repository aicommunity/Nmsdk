from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/timelearner-refactor/readbacks/Elder-ClassicRs-pair-actual-Test-primary-20261130');r={}
for name in ['terminal.json','failure.json']:
 if(O/name).is_file():
  v=json.loads((O/name).read_bytes());r[name]={k:v[k]for k in ['execution','reason','UTC','catalogue']if k in v}
print(json.dumps(r))
'''
print(remote('Elder-Rs-primary-archive-last','11',s))
