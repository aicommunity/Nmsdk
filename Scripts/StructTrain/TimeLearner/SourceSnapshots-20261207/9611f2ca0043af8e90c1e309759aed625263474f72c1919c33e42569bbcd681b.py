from tl_remote_api_20261130 import *
import concurrent.futures
v=json.loads(json.loads((T/'tl-cycle-win8-classic11-final-20261130.json').read_bytes())['stdout']);assert v['kernel_live']is False;print('NEWTEST',[(k,v[k]['terminal']['counts'],v[k]['terminal']['threshold'])for k in ['confirmation-closed.json','frozen-test-closed.json']]);tree=ast.parse((T/'tl-cycle-analysis-20261130.py').read_text('utf8'));jobs=ast.literal_eval(next(x.value for x in tree.body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='jobs'for t in x.targets)));s=jobs['branchpsi25-test-audit'][1].replace('branchns-psi25-m40-win8-diagnostic-recognition-20261130','classicns-psi10-m40-win8-diagnostic-recognition-20261130')
s4=r'''from pathlib import Path
import json
R=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Console0d-runtime-portability4-20261130-r2/restored');r={}
for name in ['execution.json','job.json','train_stopped_summary.json']:
 r[name]=[str(p.relative_to(R))for p in(R/'primary').rglob(name)]
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 futures={e.submit(remote,'classic11-complete-audit-timing','8',s,py='C:/Python313/python.exe',timeout=55):'audit',e.submit(remote,'worker4-full-Train-archive-paths','4',s4):'paths'}
 for f in concurrent.futures.as_completed(futures):
  name=futures[f];value=f.result()
  if name=='audit':print('audit',[(k,x['audit']['metrics']['pooled_counts'],[r['spike_times_from_last_input']for r in x['timing']['trials']if r['label']=='target'])for k,x in value['phases'].items()])
  else:print(json.dumps(value))
