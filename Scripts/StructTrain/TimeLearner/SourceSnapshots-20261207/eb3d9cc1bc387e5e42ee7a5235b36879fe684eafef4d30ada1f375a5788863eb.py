from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path(BASE);C=B/'controls'/JOB;O=B/'jobs'/C.name;sys.path.insert(0,str(B/ACTOR))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
api,k=_kernel();owner=json.loads((C/'owner.json').read_bytes())if(C/'owner.json').is_file()else None
files={}
paths=[C/'failure.json',C/'startup-failure.json',C/'progress.json',O/'failure.json',O/'terminal.json']+list(O.glob('*/terminal.json'))+list(O.glob('*/failure.json'))
for p in paths:
 if p.is_file():
  v=json.loads(p.read_bytes());files[str(p.relative_to(B))]={a:v[a]for a in v if a not in ['traceback','log','trials','cases','baselines','confirmations','tests']}
ps=r"@(Get-CimInstance Win32_Process -Filter \"Name='NeuroModelerConsole.exe'\" | Select-Object ProcessId,ParentProcessId,CommandLine,WorkingSetSize) | ConvertTo-Json -Depth 3 -Compress";ps=ps.replace('\\"','"')
r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
if r.returncode:raise RuntimeError(r.stderr)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+C.name),owner=owner,owner_live=live(api,k,owner)if owner else None,files=files,Native_processes=json.loads(r.stdout or '[]'))))
'''
tasks=[('Win14','14','C:/Projects/TimeLearnerWorker','classic-rs-quarter-budget32-cold-win14-20261201','source-generated-catalogue-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('Win8','8','D:/Projects/TimeLearnerWorker','branch-ns-cpair-recognition-win8-20261201-r2','source-report-cache-timing-4188fa7749db-20261201','C:/Python313/python.exe -X utf8')]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={}
 for name,ip,b,j,a,py in tasks:
  script=s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ACTOR',repr(a));ast.parse(script)
  fs[pool.submit(remote,name+'-scientific-cohort-live-20261201',ip,script,py=py,timeout=60)]=name
 for f in concurrent.futures.as_completed(fs):
  try:print(json.dumps(f.result(),ensure_ascii=False))
  except Exception as e:print(fs[f],repr(e))
