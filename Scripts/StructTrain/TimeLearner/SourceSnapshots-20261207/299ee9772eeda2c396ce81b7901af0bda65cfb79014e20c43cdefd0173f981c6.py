from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);r={}
for j in p['jobs']:
 for parent in ['readbacks','controls']:
  D=B/parent/j
  if not D.exists():continue
  v={}
  for n in ['terminal.json','failure.json','exception.json','progress.json']:
   if(D/n).exists():
    q=json.loads((D/n).read_bytes());v[n]={k:x for k,x in q.items()if k not in('cases','stages','repeat','receipt','retention')}
  r[parent+'/'+j]=v
print(json.dumps(r))
'''
rows=[dict(ip='17',base='/media/user/Data/TimeLearnerRefactor',jobs=['M40-closed-ClassicNs-geometry2-to-Data2-20261130-r2']),dict(ip='8',base='D:/Projects/TimeLearnerWorker',jobs=['classic-nsgen-fourth-history-win8-20261130']),dict(ip='14',base='C:/Projects/TimeLearnerWorker',jobs=['classic-nsgen-cap32-robustness-win14-20261130-r3']),dict(ip='4',base='/home/user/Nmsdk-experiments',jobs=['Win8-NsGen-33conditions-independent-reader4-20261130'])]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 fs={e.submit(remote,'after-VPN-job-state-'+p['ip'],p['ip'],s.replace('PAYLOAD',repr(p)),py=('C:/Python313/python.exe'if p['ip']=='8'else'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'if p['ip']=='14'else'python3')):p['ip']for p in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:5500])
  except BaseException as ex:print(fs[f],str(ex))
