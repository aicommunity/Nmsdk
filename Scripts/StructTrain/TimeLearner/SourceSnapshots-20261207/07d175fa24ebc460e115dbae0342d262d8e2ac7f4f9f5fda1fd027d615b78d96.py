from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/capacitance-admission-00a75-r3-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
r={}
for n in ['resource-reservations.sqlite3','resource-reservations-disk2tb.sqlite3']:
 d=Reservations.open_existing(B/n).inspect();r[n]=d
paths=[]
for name in ['Classic-batch1-independent-gallery-agent-20261129','Elder-ClassicRs-auditedDATA-recognition-20261129-science']:
 for root in [B/'readbacks'/name,B/'requests'/name]:
  if root.is_dir():
   paths.append(dict(path=str(root),files=[str(p.relative_to(root))for p in root.rglob('*')if p.name in ('binding.json','terminal.json','owner.json','controller-binding.json','request.json')][:25]))
r['candidate_recovery_paths']=paths
print(json.dumps(r))
'''
s12=r'''from pathlib import Path
import json,sys,subprocess,socket
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/capacitance-admission-00a75-r3-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
source=B/'requests/stockgen-ns-classic-baseline-jump12-20261130';j=json.loads((source/'original-job.json').read_bytes());runtime=json.loads((source/'runtime.json').read_bytes());r=dict(host=socket.gethostname(),registry=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect(),source_configuration=j['configuration'],source_job=j,initial=json.loads((source/'initial-state.json').read_bytes()),runtime_path=str(source/'runtime.json'),source_paths=[str(p)for p in source.iterdir()if p.is_file()],runtime_source_closure=runtime['source_closure']);print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-resource-recovery-candidates17','17',s17):'17',e.submit(remote,'COn-Ns-Jump12-source','12',s12):'12'}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result()
   if fs[f]=='17':print('17',json.dumps({k:{z:y for z,y in x.items()if z not in ('leases','history','active')}if isinstance(x,dict)else x for k,x in v.items()})[:4800])
   else:print('12',v['host'],v['registry'].get('capacity'),v['registry'].get('reserved'),'source schemas',v['source_job']['schema_version'],v['source_configuration']['schema_version'],'maxwall',v['source_configuration']['maximum_wall_seconds'],'registrykeys',list(v['registry']))
  except BaseException as ex:print(fs[f],str(ex))
