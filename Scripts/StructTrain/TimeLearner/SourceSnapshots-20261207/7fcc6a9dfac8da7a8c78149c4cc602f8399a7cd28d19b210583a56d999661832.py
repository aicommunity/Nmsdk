from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);rows=[]
for name,area in p['jobs']:
 C=B/area/name;r=dict(job=name)
 for fn in ['terminal.json','failure.json','progress.json']:
  if(C/fn).is_file():
   v=json.loads((C/fn).read_bytes());r[fn]={k:v[k]for k in v if k in ['execution','reason','traceback','completed_cases','case_index','current','phase','running_study','native_conversion','catalogue','UTC','recognition_DATA']}
 if(C/'actual-C-and-parameters.json').is_file():
  c=json.loads((C/'actual-C-and-parameters.json').read_bytes());r['C_state']=c
 rows.append(r)
print(json.dumps(rows))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','python3',[('COn-native-recognition-17-20261130','readbacks')]),('12','/home/user/Nmsdk-experiments','python3',[('COn-native-recognition-12-20261130','readbacks')]),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',[('classic-nsgen-cap32-win14-33-analysis-primary-20261130','controls'),('classic-nsgen-fourth-history-win14-20261130','controls')]),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe',[('classic-nsgen-win8-fourth-analysis-primary-20261130','controls')])]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 fs={ex.submit(remote,'current-new-jobs-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,jobs=jobs))),py=py):ip for ip,b,py,jobs in rows}
 for f in concurrent.futures.as_completed(fs):
  try:r=f.result();print(fs[f],json.dumps(r)[:5000])
  except BaseException as e:print(fs[f],str(e))
