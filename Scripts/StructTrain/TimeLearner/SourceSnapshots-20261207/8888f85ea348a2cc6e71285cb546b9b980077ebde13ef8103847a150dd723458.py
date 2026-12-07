from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments');J='Jump12-algorithm-requirements836-parallel4-20261202';p=B/'requests'/J/'request.json';q=json.loads(p.read_bytes());rp=Path(q['runtime']['path']);rt=json.loads(rp.read_bytes())
def rec(p):return dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
print(json.dumps(dict(request=rec(p),runtime=rec(rp),source_closure=rt['source_closure'],source_root=q.get('source_root'),cmake_cache=q.get('cmake_cache'))))
'''
v=remote('accepted-requirement-closures-20261202','12',s)
(T/'tl-accepted-requirement-closures-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(request=v['request'],roots={k:x['head']for k,x in v['source_closure'].items()},source_root=v['source_root'])))
