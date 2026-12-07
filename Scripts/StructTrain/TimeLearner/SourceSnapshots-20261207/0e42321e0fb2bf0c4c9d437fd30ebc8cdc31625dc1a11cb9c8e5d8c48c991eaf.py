from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);r={}
for name,area in p['jobs']:
 O=B/area/name;v={}
 for fn in ['terminal.json','failure.json','progress.json']:
  if(O/fn).is_file():
   x=json.loads((O/fn).read_bytes());v[fn]={k:x[k]for k in ['execution','reason','UTC','shared_cache','cache_files','local_cache','phase','completed_conditions','full_soma_trials']if k in x}
 r[name]=v
print(json.dumps(r))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','python3',[('COn-frozen-Test-Soma-LT-gallery-17-20261130-r2','readbacks')]),('12','/home/user/Nmsdk-experiments','python3',[('COn-frozen-Test-Soma-LT-gallery-12-20261130','readbacks')]),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe',[('classic-nsgen-all33-Soma-LT-gallery-win8-20261130','controls')])]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'current-figure-jobs-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,jobs=jobs))),py=py):ip for ip,b,py,jobs in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:1500])
  except BaseException as ex:print(fs[f],str(ex))
