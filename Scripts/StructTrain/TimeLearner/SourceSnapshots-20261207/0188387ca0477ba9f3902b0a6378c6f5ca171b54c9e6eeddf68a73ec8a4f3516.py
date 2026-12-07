from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('12','/home/user/Nmsdk-experiments','rs-fourth-reset-candidate12-20261130','python3','readbacks'),('17','/media/user/Data/TimeLearnerRefactor','rs-baseline-short-continuous-target-last-m40-20261130','python3','readbacks'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-last-elder11-20261130','python3','readbacks'),('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','controls'),('8','D:/Projects/TimeLearnerWorker','classic-rs-capacitance-matched-cold-pair-win8-20261130-r2','C:/Python313/python.exe','controls'),('4','/home/user/Nmsdk-experiments','ClassicRs-baseline-fourth-reset-independent-reader4-20261130','python3','readbacks')]
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);C=B/('controls'if p['place']=='controls'else'requests')/p['job'];O=B/p['place']/p['job'];v={}
for name in ['progress.json','terminal.json','failure.json','causal-control-result.json']:
 f=O/name
 if f.is_file():v[name]=json.loads(f.read_bytes())
if p['place']=='controls':
 root=B/'jobs'/p['job'];v['tests']={}
 for f in root.glob('*tests.json'):v['tests'][f.name]={k:x for k,x in json.loads(f.read_bytes()).items()if k!='log'}
 v['preflights']={}
 for role in ['round-robin','sequential','C-On','C-Off']:
  f=root/role/'cold-start-accepted.json'
  if f.is_file():v['preflights'][role]=json.loads(f.read_bytes())
 if(C/'worker.log').is_file():v['log_tail']=(C/'worker.log').read_text('utf8')[-1500:]
print(json.dumps(v))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:
 fs={pool.submit(remote,'checkpoint-scientific-followup-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,place=place))),py=py):ip for ip,b,j,py,place in rows}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();small={k:x for k,x in v.items()if k not in ['causal-control-result.json','preflights']};print(fs[f],json.dumps(small)[:2000])
  except Exception as e:print(fs[f],repr(e))
