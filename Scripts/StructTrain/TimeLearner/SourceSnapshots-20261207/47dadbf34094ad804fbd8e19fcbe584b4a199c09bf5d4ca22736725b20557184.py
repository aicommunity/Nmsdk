from tl_remote_api_20261130 import *
import concurrent.futures
s11=r'''from pathlib import Path
import json,shutil,sys
B=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(B/'operators/fleet-workspace-466-20261130'));from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
rows={}
for n in ['rs-candidate-short-continuous-target-last-elder11-20261130','rs-candidate-short-reset-target-last-elder11-20261130']:rows[n]=sum(_allocated_output_bytes(B/'readbacks'/p)for p in [n,n+'-native'])
print(json.dumps(dict(free_bytes=shutil.disk_usage(B).free,actual_output_bytes=rows)))
'''
s14=r'''from pathlib import Path
import json
C=Path('C:/Projects/TimeLearnerWorker/controls/Win14-ClassicRs-roundrobin-cold-full-primary-20261130');print(json.dumps({n:json.loads((C/n).read_bytes())for n in ['terminal.json','failure.json']if(C/n).is_file()}))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,'Elder-next-Rs-output-budget-scope','11',s11):'11',pool.submit(remote,'Win14-roundrobin-half-archive-current','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3200])
  except Exception as e:print(fs[f],repr(e))
