from tl_remote_api_20261130 import *
import concurrent.futures
win=r'''from pathlib import Path
import sys,json,datetime
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];O=B/'jobs'/p['job'];q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
api,k=_kernel();out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for base,role in [(C,'control'),(O,'output')]:
 for name in ['progress.json','terminal.json','failure.json','dependency-acceptance.json']:
  f=base/name
  if f.is_file():out[role+'/'+name]=json.loads(f.read_bytes())
f=C/'owner.json'
if f.is_file():
 owner=json.loads(f.read_bytes());handle=k.OpenProcess(0x101000,False,owner['pid'])
 if handle:
  try:out['controller_handle']=dict(identity_matches=api.identity(handle)=={key:owner[key]for key in ['executable','creation_filetime']},signaled=api.wait(handle,0)==0)
  finally:k.CloseHandle(handle)
 else:out['controller_handle']=dict(absent=True)
for case in ['round-robin','sequential','round-robin-q4','C-On','C-Off']:
 folder=O/case;f=folder/'terminal.json'
 if f.is_file():out['case/'+case]=json.loads(f.read_bytes())
 owned=folder/'train/process/owned-process.json'
 if owned.is_file():
  owner=json.loads(owned.read_bytes());out['Native/'+case]=dict(group_closed=_group_closed(api,k,owner))
print(json.dumps(out))
'''
lin=r'''from pathlib import Path
import json,sys,datetime
B=Path('/home/user/Nmsdk-experiments');j='branch-rs-capacitance-matched-cold-pair-jump12-20261130';C=B/'requests'/j;O=B/'readbacks'/j;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.contained_process import inspect
v=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for name in ['progress.json','terminal.json','failure.json']:
 f=O/name
 if f.is_file():v[name]=json.loads(f.read_bytes())
for case in ['C-On','C-Off']:
 root=O/case;f=root/'terminal.json'
 if f.is_file():v['case/'+case]=json.loads(f.read_bytes())
 P=root/'train/process/contained'
 if(P/'request.json').is_file():
  state=inspect(P);v['Native/'+case]={k:x for k,x in state.items()if k in ['all_processes_closed','execution','state','unit','active_state','phase','kernel_identity_verified','kernel_binding_verified']}
print(json.dumps(v))
'''
rows=[('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('14','C:/Projects/TimeLearnerWorker','classic-rs-roundrobin-q4-cold-win14-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('8','D:/Projects/TimeLearnerWorker','classic-rs-capacitance-matched-cold-pair-win8-20261130-r4','C:/Python313/python.exe')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
 fs={pool.submit(remote,j+'-Native-handle-followup',ip,win.replace('PAYLOAD',repr(dict(base=b,job=j))),py=py):j for ip,b,j,py in rows};fs[pool.submit(remote,'Jump12-Rs-C-pair-Native-handle-followup','12',lin)]='Jump12'
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except Exception as e:print(fs[f],repr(e))
