from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import os,sys,json,subprocess,datetime,shutil
B=Path(BASE);sys.path.insert(0,str(B/ACTOR))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,kernel=_kernel();C=B/'controls'/JOB;owner=json.loads((C/'owner.json').read_bytes());state=task('TimeLearner-'+JOB)
ps=r"$cpu=@(Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors); $os=Get-CimInstance Win32_OperatingSystem; $p=@(Get-CimInstance Win32_Process -Filter \"Name='NeuroModelerConsole.exe'\" | Select-Object ProcessId,ParentProcessId,ExecutablePath,WorkingSetSize,PeakWorkingSetSize); [pscustomobject]@{cpu=$cpu;total_ram_bytes=([uint64]$os.TotalVisibleMemorySize*1024);available_ram_bytes=([uint64]$os.FreePhysicalMemory*1024);native=$p} | ConvertTo-Json -Depth 5 -Compress"
ps=ps.replace('\\"','"')
r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
if r.returncode:raise RuntimeError(r.stderr[-1000:])
files={}
for n in ['terminal.json','failure.json']:
 p=C/n
 if p.is_file():
  v=json.loads(p.read_bytes());files[n]={key:v.get(key)for key in ['execution','controller_execution','reason','new_cold_Train_attempts']}
d=shutil.disk_usage(B)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker=NAME,resources=json.loads(r.stdout),controller_live=live(api,kernel,owner),task=state,terminal_files=files,disk=dict(path=str(B),free_bytes=d.free,total_bytes=d.total),host_lock=str(B/'locks/worker.lock'))))
'''
tasks=[('Win14','14','C:/Projects/TimeLearnerWorker','source-generated-catalogue-20261130','classic-rs-roundrobin-q4-cold-win14-20261201-r2','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('Win8','8','D:/Projects/TimeLearnerWorker','source-report-cache-timing-4188fa7749db-20261201','branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201','C:/Python313/python.exe -X utf8')]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={pool.submit(remote,n+'-parallel-capacity-20261201',ip,s.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('JOB',repr(j)).replace('NAME',repr(n)),py=py,timeout=60):n for n,ip,b,a,j,py in tasks}
 for f in concurrent.futures.as_completed(fs):
  try:print(json.dumps(f.result(),ensure_ascii=False))
  except Exception as e:print(json.dumps(dict(worker=fs[f],error=repr(e))))
