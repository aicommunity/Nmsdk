from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys,importlib.util
B=Path('/home/user/Nmsdk-experiments');C=B/'requests/jump12-gen-ns-pair-test-20261130';q=json.loads((C/'request.json').read_bytes());S=Path(q['sdk']);count=0;size=0;links=[]
for p in S.rglob('*'):
 if '.git'in p.relative_to(S).parts:continue
 if p.is_file():count+=1;size+=p.stat().st_size
 if p.is_symlink():links.append(str(p))
print(json.dumps(dict(sdk=q['sdk'],sdk_files=count,sdk_bytes=size,sdk_symlinks=links,matplotlib=str(importlib.util.find_spec('matplotlib')),runtime=q['runtime'])))
'''
print(remote('Jump12-SDK-archive-inventory','12',s))
