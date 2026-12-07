from tl_remote_api_20261130 import *
import concurrent.futures
s11=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='stockgen-ns-classic-portable-preflight-elder-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','preflight-accepted.json']if(O/n).is_file()};r['controller_directory']=str(B/'readbacks'/(j+'-controller'));print(json.dumps(r))
'''
tree=ast.parse((T/'tl-cycle-analysis-20261130.py').read_text('utf8'));jobs=ast.literal_eval(next(x.value for x in tree.body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='jobs'for t in x.targets)));s8=jobs['branchpsi25-test-audit'][1].replace('branchns-psi25-m40-win8-diagnostic-recognition-20261130','branchns-psi10-m40-win8-diagnostic-recognition-20261130')
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Elder-current-runtime-native-admission','11',s11):'Elder',e.submit(remote,'branch12-actual-audit-timing','8',s8,py='C:/Python313/python.exe',timeout=55):'Win8'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result()
  if k=='Win8':print([(p,r['audit']['metrics']['pooled_counts'],[t['spike_times_from_last_input']for t in r['timing']['trials']if t['label']=='target'])for p,r in v['phases'].items()])
  else:print(k,json.dumps(v))
