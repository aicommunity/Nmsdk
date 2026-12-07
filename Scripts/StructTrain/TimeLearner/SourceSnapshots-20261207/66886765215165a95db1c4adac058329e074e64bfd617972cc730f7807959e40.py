from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('12','/home/user/Nmsdk-experiments','rs-fourth-reset-candidate12-20261130','python3','readbacks'),('17','/media/user/Data/TimeLearnerRefactor','rs-fourth-reset-baseline17-20261130','python3','readbacks'),('4','/home/user/Nmsdk-experiments','Elder-ClassicRs-pair-independent-reader4-20261130','python3','readbacks'),('8','D:/Projects/TimeLearnerWorker','ClassicNsGen-Win8-all33-Soma-LT-report-publication-20261130','C:/Python313/python.exe','controls'),('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','controls')]
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);C=B/('controls'if p['place']=='controls'else'requests')/p['job'];O=B/p['place']/p['job'];rows={}
for name in ['progress.json','terminal.json','failure.json','causal-control-result.json','target_first-result.json','foil_first-result.json','traversal-codec-tests.json']:
 path=O/name
 if path.is_file():
  v=json.loads(path.read_bytes())
  if name.endswith('tests.json'):v={k:x for k,x in v.items()if k!='log'}
  rows[name]=v
if(C/'worker.log').is_file():rows['log_tail']=(C/'worker.log').read_text('utf8')[-1800:]
print(json.dumps(rows))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as pool:
 fs={pool.submit(remote,'active-owned-status-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,place=place))),py=py):ip for ip,b,j,py,place in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except Exception as e:print(fs[f],repr(e))
