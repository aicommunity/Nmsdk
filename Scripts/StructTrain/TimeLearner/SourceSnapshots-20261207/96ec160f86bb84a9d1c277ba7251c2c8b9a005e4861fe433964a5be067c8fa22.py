from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/'readbacks'/('COn-full-primary-audit-'+p['ip']+'-20261130');r={}
for n in ['terminal.json','failure.json']:
 if(O/n).exists():r[n]=json.loads((O/n).read_bytes())
if(O/'full-primary-audit.json').is_file():
 a=json.loads((O/'full-primary-audit.json').read_bytes());t=a['training_audit'];r['audit_keys']=list(t);r['C_related']={k:v for k,v in t.items()if'capacitance'in k}
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-full-primary-audit-closed-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,ip=ip)))):ip for ip,b in [('12','/home/user/Nmsdk-experiments'),('17','/media/user/Data/TimeLearnerRefactor')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except BaseException as ex:print(fs[f],str(ex))
