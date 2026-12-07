from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');r=[]
for n in ['stockgen-ns-branch-geometry2-m40-20261130','stockgen-ns-classic-roundrobin1-m40-20261130','stockgen-ns-classic-geometry2-m40-20261130']:
 for root in [B/'readbacks'/n,B/'readbacks'/(n+'-controller'),B/'requests'/n]:
  for p in root.rglob('*'):
   if p.is_symlink()or not(p.is_file()or p.is_dir()):r.append(dict(path=str(p),type='symlink'if p.is_symlink()else'other',target=str(p.resolve(strict=False)),exists=p.exists()))
print(json.dumps(r))
'''
print(remote('M40-three-policy-special-files','17',s))
