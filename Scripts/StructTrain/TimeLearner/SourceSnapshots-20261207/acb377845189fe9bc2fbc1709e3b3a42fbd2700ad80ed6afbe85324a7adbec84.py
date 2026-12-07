from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
P=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Train-Test-SDK-independent-replay4-20261130/primary');r={}
for s in ['source-0/train/process/result.json','source-7/stockgen-ns-classic-baseline-jump12-20261130-baseline/run-manifest.json','source-7/stockgen-ns-classic-baseline-jump12-20261130-baseline/native/job.json']:
 q=json.loads((P/s).read_bytes());r[s]=dict(keys=list(q),identities={k:v for k,v in q.items()if k in('runtime_fingerprint','runtime_identity','source_closure')})
print(json.dumps(r))
'''
s14=r'''import subprocess,json
r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddMinutes(-35); Id=1074,6005,6006,41} -ErrorAction SilentlyContinue | Select-Object -First 8 TimeCreated,Id,Message | ConvertTo-Json -Compress"],capture_output=True,text=True);print(json.dumps(dict(stdout=r.stdout,stderr=r.stderr[-500:])))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Jump12-source-manifest-contract4','4',s4):'4',e.submit(remote,'Win14-task-interruption-system-events','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3600])
  except BaseException as ex:print(fs[f],str(ex))
