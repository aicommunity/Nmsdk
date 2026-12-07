from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);rows={}
for job,area in p['jobs']:
 O=B/area/job;r={}
 for fn in ['terminal.json','failure.json','progress.json']:
  if(O/fn).exists():
   v=json.loads((O/fn).read_bytes());r[fn]={k:v[k]for k in ['execution','reason','UTC','completed','completed_cases','case_index','current','catalogue','observations_reaudited']if k in v}
 rows[job]=r
print(json.dumps(rows))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','python3',[('COn-Train-actual-Test-complete-primary-17-20261130-r2','readbacks')]),('12','/home/user/Nmsdk-experiments','python3',[('COn-Train-actual-Test-complete-primary-12-20261130-r2','readbacks')]),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',[('classic-nsgen-fourth-history-win14-20261130','controls')]),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe',[('classic-nsgen-win8-fourth-analysis-primary-20261130','controls')]),('4','/home/user/Nmsdk-experiments','python3',[('Win14-NsGen-cap32-33conditions-independent-reader4-20261130','readbacks')])]
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as e:
 fs={e.submit(remote,'completed-blocks-current-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,jobs=jobs))),py=py):ip for ip,b,py,jobs in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:1200])
  except BaseException as ex:print(fs[f],str(ex))
