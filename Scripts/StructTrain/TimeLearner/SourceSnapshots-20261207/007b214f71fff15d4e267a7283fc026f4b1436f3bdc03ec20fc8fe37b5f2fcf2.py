from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);O=B/p['area']/p['job'];r={}
for name in ['terminal.json','failure.json','progress.json','archive-published.json']:
 if(O/name).is_file():
  v=json.loads((O/name).read_bytes());r[name]={k:v[k]for k in ['execution','reason','UTC','shared_cache','catalogue','phase','completed_conditions','full_soma_trials']if k in v}
print(json.dumps(r))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','python3','readbacks','COn-closed-figure-publication-17-20261130'),('12','/home/user/Nmsdk-experiments','python3','readbacks','COn-closed-figure-publication-12-20261130'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe','controls','classic-nsgen-all33-Soma-LT-gallery-win8-20261130-r2')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'last-figure-publication-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,area=a))),py=py):ip for ip,b,py,a,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:1800])
  except BaseException as ex:print(fs[f],str(ex))
