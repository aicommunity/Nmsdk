from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2';r=dict(records={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','branch-source-control-comparison.json']if(O/n).is_file()},completed={p.name:json.loads(p.read_bytes())for p in O.glob('*-result.json')});g=json.loads((B/'readbacks/stockgen-ns-classic-m40-20261130/train/native/composite-measurements/group-000012.json').read_bytes())['candidate_binding']['model_identity'];fresh=json.loads((B/'readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130/classic-Ns1/native/initial-state.json').read_bytes())['identity'];changes=[]
def diff(a,b,path='$'):
 if type(a)is not type(b):changes.append(dict(path=path,a_type=type(a).__name__,b_type=type(b).__name__));return
 if type(a)is dict:
  if set(a)!=set(b):changes.append(dict(path=path,a_only=list(set(a)-set(b)),b_only=list(set(b)-set(a))))
  for k in sorted(set(a)&set(b)):diff(a[k],b[k],path+'.'+k)
 elif type(a)is list:
  if len(a)!=len(b):changes.append(dict(path=path,a_length=len(a),b_length=len(b)));return
  for i,(x,y)in enumerate(zip(a,b)):diff(x,y,path+'['+str(i)+']')
 elif a!=b:changes.append(dict(path=path,a=a,b=b))
diff(g['model'],fresh['model']);r['fresh_model_identity_comparison']=dict(source_sha256=g['sha256'],fresh_sha256=fresh['sha256'],differences=changes);print(json.dumps(r))
'''
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Win14-ClassicNsGen-cap32-independent-Soma-LT-gallery4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()}))
'''
jobs={'M40-Ns-results-and-model-identity':('17','python3',s17),'Worker4-Classic32-gallery':('4','python3',s4)}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'next-cycle-'+k,*[v[0],v[2]],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();print(k,json.dumps(v)[:4000])
