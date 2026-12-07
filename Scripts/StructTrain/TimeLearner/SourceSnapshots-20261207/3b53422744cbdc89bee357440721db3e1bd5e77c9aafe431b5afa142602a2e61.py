from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,hashlib,datetime,subprocess
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/sdk-ps-r6-build-20261202-r2'
spec=json.loads((O/'specification.json').read_bytes());source=Path(spec['source_root']);runtime=Path(spec['runtime_root'])
def rec(p):
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return {'path':str(p),'size':p.stat().st_size,'sha256':h}
names=['terminal.json','build-result.json','specification.json','source-before.json','dependencies-before.json.gz','tools-before.json','build-process/owned-process.json']
d={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'specification':spec,'original_records':{n:rec(O/n)for n in names},'original_values':{n:json.loads((O/n).read_bytes())for n in ['terminal.json','build-result.json','build-process/owned-process.json']},'expected_targets':{n:rec(runtime/n)for n in ['NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe','Test_PulseLib_CandidateWindowPolicy.exe']},'profile':{n:rec(source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'/n)for n in ['audit-closed-build.py','validate-native.py']}}
cmd="Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|NeuroModeler|MSBuild|ninja|cl.exe' } | Select-Object ProcessId,Name,SessionId,CommandLine | ConvertTo-Json -Compress"
q=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);d['current_processes']=json.loads(q.stdout)if q.returncode==0 and q.stdout.strip()else None
print(json.dumps(d))
'''
d=remote('Win14-R6-closed-build-inputs-20261202','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50)
(T/'tl-Win14-R6-closed-build-inputs-20261202.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in d.items()if k not in ['original_records','specification']},ensure_ascii=False))
print(json.dumps({'specification':d['specification']},ensure_ascii=False))
