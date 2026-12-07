from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,shutil
A=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');B=Path('/media/user/Data/TimeLearnerRefactor');r={'free_bytes':shutil.disk_usage(A).free}
for p in(A,A/'cache',A/'cache/timelearner',B,B/'readbacks'):
 if p.is_dir():r[str(p)]=[dict(name=x.name,kind='symlink'if x.is_symlink()else'dir'if x.is_dir()else'file',size=x.lstat().st_size)for x in p.iterdir()][:100]
print(json.dumps(r))
'''
r=remote('M40-confirmed-cache-retirement-inventory','17',s)
(T/'tl-M40-confirmed-cache-retirement-inventory-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
