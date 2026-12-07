from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/('COn-same-matrix-recognition-'+p['ip']+'-20261130');r={}
for n in ['result.json','failure.json','terminal.json']:
 if(O/n).exists():
  v=json.loads((O/n).read_bytes())
  if n=='result.json':v=dict(phases=[{k:x[k]for k in ['phase','execution','counts','model_revision','threshold','proposal']if k in x}for x in v['phases']],protocol=v['protocol'])
  elif n=='failure.json':v={k:v[k]for k in ['reason']}
  r[n]=v
print(json.dumps(r))
'''
for ip,b in [('17','/media/user/Data/TimeLearnerRefactor'),('12','/home/user/Nmsdk-experiments')]:
 r=remote('COn-recognition-result-'+ip,ip,s.replace('PAYLOAD',repr(dict(ip=ip,base=b))));print(ip,json.dumps(r)[:2000])
