from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('11','/home/user/timelearner-refactor','ClassicRs-candidate-short-reset-and-stream-full-primary-20261130','python3','readbacks'),('17','/media/user/Data/TimeLearnerRefactor','rs-baseline-short-continuous-target-first-m40-20261130','python3','readbacks'),('12','/home/user/Nmsdk-experiments','branch-rs-capacitance-matched-cold-pair-jump12-20261130','python3','readbacks'),('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','controls'),('8','D:/Projects/TimeLearnerWorker','classic-rs-capacitance-matched-cold-pair-win8-20261130-r4','C:/Python313/python.exe','controls')]
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/p['where']/p['job'];v={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(O/n).is_file()};print(json.dumps(v))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as pool:
 fs={pool.submit(remote,'evening-active-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,where=where))),py=py):ip for ip,b,j,py,where in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3100])
  except Exception as e:print(fs[f],repr(e))
