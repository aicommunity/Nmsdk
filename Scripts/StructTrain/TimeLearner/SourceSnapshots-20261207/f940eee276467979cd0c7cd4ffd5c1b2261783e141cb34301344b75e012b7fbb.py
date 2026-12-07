from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path(BASE);C=B/'controls'/JOB;O=B/'jobs'/C.name;sys.path.insert(0,str(B/ACTOR))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
api,k=_kernel();owner=json.loads((C/'owner.json').read_bytes())if(C/'owner.json').is_file()else None
files={}
for p in [C/'failure.json',C/'startup-failure.json',O/'failure.json',O/'terminal.json']+list(O.glob('*/terminal.json'))+list(O.glob('*/*/terminal.json'))+list(O.glob('*/failure.json'))+list(O.glob('*/*/failure.json')):
 if p.is_file():
  v=json.loads(p.read_bytes());files[str(p.relative_to(B))]={a:v[a]for a in v if a not in ['cases','waveforms_and_models','metrics','traceback']}
ps=r"@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|NeuroModeler' } | Select-Object ProcessId,ParentProcessId,Name,WorkingSetSize,PeakWorkingSetSize,CommandLine) | ConvertTo-Json -Depth 3 -Compress"
result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW);require=lambda x:None if x else (_ for _ in()).throw(RuntimeError(result.stderr));require(result.returncode==0)
processes=json.loads(result.stdout);processes=processes if isinstance(processes,list)else[processes];processes=[p for p in processes if JOB in str(p.get('CommandLine'))or p['Name']=='NeuroModelerConsole.exe']
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+C.name),owner=owner,owner_live=live(api,k,owner)if owner else None,files=files,owned_processes=processes)))
'''
tasks=[('Win14','14','C:/Projects/TimeLearnerWorker','console-parallel-1-2-4-7-win14-20261201','source-generated-catalogue-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('Win8','8','D:/Projects/TimeLearnerWorker','branch-ns-cpair-full-audit-cohort-win8-20261201','source-report-cache-timing-4188fa7749db-20261201','C:/Python313/python.exe -X utf8')]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 futures={}
 for name,ip,b,j,a,py in tasks:
  script=s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ACTOR',repr(a));ast.parse(script)
  futures[pool.submit(remote,name+'-parallel-current-jobs-20261201',ip,script,py=py,timeout=60)]=name
 for f in concurrent.futures.as_completed(futures):
  try:print(json.dumps(f.result(),ensure_ascii=False))
  except Exception as e:print(futures[f],repr(e))
