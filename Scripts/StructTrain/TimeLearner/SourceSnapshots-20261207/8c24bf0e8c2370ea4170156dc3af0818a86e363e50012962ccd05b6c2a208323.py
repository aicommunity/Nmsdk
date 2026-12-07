from pathlib import Path
import os,sys,json
from concurrent.futures import ThreadPoolExecutor
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s14=r'''
from pathlib import Path
import json,datetime,subprocess
B=Path('C:/Projects/TimeLearnerWorker');job='win14-physical-snapshot-r6-closed-acceptance-20261202';d={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':{}}
for n in [job,job+'-audit',job+'-native']:
 O=B/'jobs'/n
 for name in ['owner.json','failure.json','terminal.json','exception.json','audit.json','native-gate/result.json','closed-build-audit-process.json','native18-process.json']:
  p=O/name
  if p.is_file():d['files'][n+'/'+name]=json.loads(p.read_bytes())
cmd="Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|Test_Pulse' } | Select-Object ProcessId,ParentProcessId,Name,SessionId,CommandLine | ConvertTo-Json -Compress"
q=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);d['current_processes']=json.loads(q.stdout)if q.returncode==0 and q.stdout.strip()else None
print(json.dumps(d))
'''
s8=r'''
from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-rs-quarter20k-group18000-cold-win8-20261202';q=json.loads((C/'request.json').read_bytes())
d={'request_keys':list(q),'request':{k:v for k,v in q.items()if any(w in k.lower() for w in ['source','runtime','sdk','actor'])}}
print(json.dumps(d))
'''
def call14():return remote('current-Win14-R6-closed-acceptance-20261202','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50)
def call8():return remote('current-Win8-targeted-runtime-inputs-20261202','8',s8,py='C:/Python313/python.exe',timeout=45)
with ThreadPoolExecutor(2)as pool:
 futures={'14':pool.submit(call14),'8':pool.submit(call8)}
 for name,f in futures.items():
  try:
   v=f.result();(T/('tl-current-Windows-'+name+'-gates-20261202.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'host':name,**v},ensure_ascii=False))
  except Exception as e:print(json.dumps({'host':name,'error':repr(e)}))
