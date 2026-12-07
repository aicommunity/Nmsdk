from tl_remote_api_20261130 import *
r=json.loads((T/'tl-cycle-Jump12-catalogue-layout4-20261130.json').read_bytes());v=json.loads(r['stdout'])
for c in v['catalogues']:
 b=c['bundle_excerpt'];m=b['members'];print(c['name'],'catalogue',json.dumps(c['catalogue']),'roots',sorted(set(k.split('/')[0]for k in m)),'examples',[k for k in m if k.endswith(('native/execution.json','loaded-files.json','runtime-manifest.json','result.json','index.html'))][:35])
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Ctrim-four-native-preflights-M40-20261130-r2';out={}
for p in O.rglob('run-manifest.json'):
 q=json.loads(p.read_bytes());out[str(p.relative_to(O))]={k:v for k,v in q.items()if k in('execution','validity','reason','diagnostics','process','training_outcome')}
for p in O.rglob('stderr*'):
 if p.is_file():out[str(p.relative_to(O))]=p.read_text(errors='replace')[-2500:]
for p in O.rglob('execution.json'):
 q=json.loads(p.read_bytes());out[str(p.relative_to(O))]={k:q[k]for k in ('execution','model_revision','integration')if k in q}
print(json.dumps(out))
'''
print(remote('Ctrim-preflight-actual-status','17',s))
