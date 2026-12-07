from tl_data4_ops_20261206 import *
s="""from pathlib import Path
import json,os
paths=[Path('/home/user/timelearner-refactor/readbacks/s06-configured-analysis-a3'),Path('/home/user/tl-agent/lib')];r=[]
for root in paths:
 for p in root.rglob('*'):
  if p.is_symlink():
   t=p.resolve(strict=False);r.append(dict(path=str(p),target=os.readlink(p),resolved=str(t),exists=t.exists(),directory=t.is_dir(),bytes=t.stat().st_size if t.is_file()else None))
print(json.dumps(r))
"""
x=remote(17,s);save('tl-data4-M40-deferred-link-targets-20261206.json',x);print(json.dumps(x))
