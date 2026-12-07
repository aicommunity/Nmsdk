from pathlib import Path
import json,os,sys,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/classic-ns-geometry8-native-eval-jump12-20261202';q=json.loads((O/'result.json').read_bytes())
def shape(x,depth=0):
 if isinstance(x,dict):return {k:shape(v,depth+1)for k,v in x.items()if k not in ('cases','trials','observations','source_model_data','results')}
 if isinstance(x,list):return [shape(v,depth+1)for v in x]if len(x)<10 else dict(list_length=len(x))
 return x
N=B/'readbacks/Jump12-physical-before-history-native10-20261202';logs={}
for f in [N/'failure.json',N/'snapshot/configure-result.json',N/'snapshot/compile-result.json',N/'snapshot/effective-options.json']:
 if f.is_file():logs[str(f.relative_to(N))]=json.loads(f.read_bytes())
print(json.dumps(dict(scientific_result=q,shape=shape(q),build_status=logs)))
'''
r=remote('geometry8-final-science-and-snapshot-build','12',s,timeout=45);(T/'tl-geometry8-final-science-and-snapshot-build-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(shape=r['shape'],build_status=r['build_status']),ensure_ascii=False))
