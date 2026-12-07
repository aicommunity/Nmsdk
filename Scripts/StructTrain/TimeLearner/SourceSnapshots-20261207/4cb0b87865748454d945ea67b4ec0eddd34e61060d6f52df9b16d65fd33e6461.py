from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;C=Path(p['base'])/'controls'/('hidden-controller-proof-'+p['ip']+'-20261130');r={}
if(C/'result.json').exists():r['result']=json.loads((C/'result.json').read_bytes())
r['log']=(C/'worker.log').read_text(errors='replace')[-1500:]if(C/'worker.log').exists()else''
if p['ip']=='14':
 P=Path(p['base'])/'controls/classic-nsgen-cap32-robustness-win14-20261130-r3'
 for n in ['progress.json','failure.json','terminal.json']:
  if(P/n).exists():
   q=json.loads((P/n).read_bytes());r[n]={k:v for k,v in q.items()if k not in ('stages','repeat')}
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'hidden-controller-proof-result-'+ip,ip,s.replace('PAYLOAD',repr(dict(ip=ip,base=b))),py=py):ip for ip,b,py in [('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3700])
  except BaseException as ex:print(fs[f],str(ex))
