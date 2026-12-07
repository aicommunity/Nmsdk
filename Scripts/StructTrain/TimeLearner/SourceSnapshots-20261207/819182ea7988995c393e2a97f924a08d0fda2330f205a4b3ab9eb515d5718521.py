from pathlib import Path
import os,sys,json
from concurrent.futures import ThreadPoolExecutor
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,subprocess,datetime,os
B=Path(BASE);O=B/'jobs'/JOB;C=B/'controls'/JOB
out={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host':HOST,'job':JOB,'files':{}}
for n in ['owner.json','failure.json','terminal.json','gate-result.json','native-gate/result.json','native-gate/process/result.json']:
 p=O/n
 if p.is_file():out['files'][n]=json.loads(p.read_bytes())
if (C/'request.json').is_file():
 q=json.loads((C/'request.json').read_bytes());out['helper_paths']={root:(Path(q[root])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1').is_file()for root in ['actor','source_root']}
cmd="[Console]::OutputEncoding=[Text.UTF8Encoding]::new(); $s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder('\\');try{$t=$f.GetTask('TASK');@{exists=$true;state=$t.State;last_result=$t.LastTaskResult;user=$t.Definition.Principal.UserId;action=$t.Definition.Actions.Item(1).Path}|ConvertTo-Json -Compress}catch{@{exists=$false;error=$_.Exception.Message}|ConvertTo-Json -Compress}"
cmd=cmd.replace('TASK',TASK)
p=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);out['task']=p.stdout.decode('utf8',errors='replace');out['task_error']=p.stderr.decode('utf8',errors='replace')[-1000:]
cmd="[Console]::OutputEncoding=[Text.UTF8Encoding]::new();Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|Test_Pulse' } | Select-Object ProcessId,ParentProcessId,Name,SessionId,CommandLine | ConvertTo-Json -Compress"
p=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);out['processes']=p.stdout.decode('utf8',errors='replace')
print(json.dumps(out))
'''
rows=[('14','C:/Projects/TimeLearnerWorker','win14-physical-snapshot-r6-native18-20261202-r3','TimeLearner-Win14-physical-r6-native18-20261202-r3','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('8','D:/Projects/TimeLearnerWorker','win8-finite-lifecycle-transfer15-20261202-r2','TimeLearner-Win8-finite-transfer15-20261202-r2','C:/Python313/python.exe -X utf8')]
def one(row):
 ip,B,job,task,py=row;script=s.replace('BASE',repr(B)).replace('JOB',repr(job)).replace('HOST',repr(ip)).replace('TASK',repr(task));return remote('finite-native-acceptance-current-'+ip+'-20261202',ip,script,py=py,timeout=50)
# TASK replacement also occurs in the command literal: quote it as a variable.
s=s.replace("'TASK'","$taskName")
for row in rows:
 try:
  ip,B,job,task,py=row;script=s.replace('BASE',repr(B)).replace('JOB',repr(job)).replace('HOST',repr(ip));script="TASK="+repr(task)+'\n'+script.replace("$taskName","'"+task+"'")
  d=remote('finite-native-acceptance-current-'+ip+'-20261202',ip,script,py=py,timeout=50)
  (T/('tl-finite-native-acceptance-current-'+ip+'-20261202.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(d,ensure_ascii=False))
 except Exception as e:print(json.dumps({'host':row[0],'error':repr(e)}))
