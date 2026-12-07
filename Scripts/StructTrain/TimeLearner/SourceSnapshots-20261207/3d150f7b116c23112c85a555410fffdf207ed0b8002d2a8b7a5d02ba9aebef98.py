from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('12','/home/user/Nmsdk-experiments','rs-fourth-reset-candidate12-20261130','python3','readbacks'),('17','/media/user/Data/TimeLearnerRefactor','ClassicRs-baseline-fourth-reset-Soma-LT-report-20261130','python3','readbacks'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-last-elder11-20261130','python3','readbacks'),('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','controls')]
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);C=B/('controls'if p['place']=='controls'else'requests')/p['job'];O=B/p['place']/p['job'];v={}
for name in ['progress.json','terminal.json','failure.json','causal-control-result.json']:
 f=O/name
 if f.is_file():v[name]=json.loads(f.read_bytes())
if p['ip']=='14':
 root=B/'jobs'/p['job'];v['native_probe_json_count']=len(list(root.rglob('train_stopped_trial_*.json')));tests=root/'traversal-codec-tests.json'
 if tests.is_file():v['tests']={k:x for k,x in json.loads(tests.read_bytes()).items()if k!='log'}
print(json.dumps(v))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
 fs={pool.submit(remote,'scientific-followup-snapshot-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,place=place,ip=ip))),py=py):ip for ip,b,j,py,place in rows}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();print(fs[f],json.dumps({k:x for k,x in v.items()if k!='causal-control-result.json'})[:3300])
  except Exception as e:print(fs[f],repr(e))
