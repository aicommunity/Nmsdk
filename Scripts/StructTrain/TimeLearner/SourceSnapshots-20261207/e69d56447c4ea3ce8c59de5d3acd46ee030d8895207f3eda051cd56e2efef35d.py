from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);O=B/p['area']/p['job'];r={}
for n in ['terminal.json','failure.json','progress.json']:
 if(O/n).is_file():
  v=json.loads((O/n).read_bytes());r[n]={k:v[k]for k in ['execution','reason','UTC','catalogue','local_viewer','local_cache','full_soma_trials','LT_trials','completed_conditions','phase']if k in v}
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Rs-cycle-completed-gallery-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,area=a))),py=py):ip for ip,b,j,a,py in [('11','/home/user/timelearner-refactor','Elder-ClassicRs-pair-Soma-LT-report-20261130','readbacks','python3'),('8','D:/Projects/TimeLearnerWorker','classic-nsgen-all33-Soma-LT-gallery-win8-20261130-r2','controls','C:/Python313/python.exe')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:2000])
  except BaseException as ex:print(fs[f],str(ex))
