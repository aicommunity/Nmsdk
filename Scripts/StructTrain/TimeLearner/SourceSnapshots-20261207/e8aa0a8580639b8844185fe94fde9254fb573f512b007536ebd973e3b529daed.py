from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
win=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('D:/Projects/TimeLearnerWorker');J='branch-ns-quarter-cadence32-parallel4-win8-20261201';C=B/'controls'/J;O=B/'jobs'/J;sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
api,k=_kernel();owner=json.loads((C/'owner.json').read_bytes())if(C/'owner.json').is_file()else None;files={}
for p in [C/'failure.json',C/'startup-failure.json',C/'progress.json',O/'failure.json',O/'terminal.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[p.name]={a:x for a,x in v.items()if a not in ['cases','trials','log','traceback']}
  if 'traceback'in v:files[p.name]['traceback_tail']=v['traceback'][-2200:]
ps=r"@(Get-CimInstance Win32_Process -Filter \"Name='NeuroModelerConsole.exe'\" | Select-Object ProcessId,ParentProcessId,WorkingSetSize) | ConvertTo-Json -Compress";ps=ps.replace('\\"','"');p=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0,p.stderr
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+J),owner=owner,owner_live=live(api,k,owner)if owner else None,files=files,conditions_declared=(O/'declared-controls/conditions.json').is_file(),Native=json.loads(p.stdout or'[]'))))
'''
lin=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r3';C=B/'requests'/J;O=B/'readbacks'/J;cache=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache')/J;files={}
for p in [C/'startup-or-operation-failure.json',O/'failure.json',O/'terminal.json',O/'restoration.json',O/'independent-reader.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[p.name]={k:x for k,x in v.items()if k not in ['cases','monitor_errors','traceback','omitted_redundant_aliases']}
  if'traceback'in v:files[p.name]['traceback_tail']=v['traceback'][-2200:]
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True).splitlines());kernel=None
if state['MainPID']!='0':
 p=Path('/proc',state['MainPID']);kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmRSS','VmHWM']}if p.exists()else None
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=state,kernel=kernel,files=files,prepared=(cache/'prepared/sources.json').is_file(),soma_figures=len(list((cache/'soma-figures').glob('*.png'))),LT_figures=len(list((cache/'LT-figures').glob('*.png'))))))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={pool.submit(remote,'Win8-parallel-Ns32-current-20261201','8',win,py='C:/Python313/python.exe -X utf8',timeout=60):'Win8',pool.submit(remote,'M40-Data2-independent-gallery-current-r3-20261201','17',lin,timeout=60):'M40'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result(),ensure_ascii=False))
  except Exception as e:print(fs[f],repr(e))
