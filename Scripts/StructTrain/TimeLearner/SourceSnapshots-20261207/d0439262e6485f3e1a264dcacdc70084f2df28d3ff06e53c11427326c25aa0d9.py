from pathlib import Path
import json,ctypes as C,ctypes.wintypes as W,sys,os
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-count-frozen-new-foils-a1';o=b/'jobs'/c.name;sys.path.insert(0,str(b/'source-count-frozen-study-win-a1'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
out={}
for n in ('state.json','owner.json','orchestration-terminal.json','orchestration-exception.json','prepare-result.json','prepared-condition-commit.json'):
 p=c/n
 if p.exists():out[n]=json.loads(p.read_bytes())
if 'owner.json' in out:
 v=out['owner.json'];h=k.OpenProcess(0x101000,False,v['pid'])
 if h:
  try:
   identity=api.identity(h);out['actual_supervisor_live']=dict(pid=v['pid'],matching=identity['creation_filetime']==v['creation_filetime'] and os.path.samefile(identity['executable'],v['executable']),running=api.running(h),identity=identity)
  finally:api.close(h)
 else:out['actual_supervisor_live']=dict(pid=v['pid'],running=False,error=C.get_last_error())
p=o/'process/owned-process.json'
if p.exists():
 v=json.loads(p.read_bytes());h=k.OpenProcess(0x101000,False,v['pid'])
 if h:
  try:
   identity=api.identity(h);out['actual_native_live']=dict(pid=v['pid'],matching=identity['creation_filetime']==v['creation_filetime'] and os.path.samefile(identity['executable'],v['executable']),running=api.running(h),identity=identity)
  finally:api.close(h)
 else:out['actual_native_live']=dict(pid=v['pid'],running=False,error=C.get_last_error())
out['raw_trial_files_present']=sum(1 for p in (o/'native').glob('trial-*.json'))
for n in ('terminal.json','exception.json','process-result.json'):
 p=o/n
 if p.exists():out['output/'+n]=json.loads(p.read_bytes())
p=c/'specification.json'
if p.exists():
 v=json.loads(p.read_bytes());out['prepared_specification']={k:v[k] for k in ('study','expected_trials','model_revision','threshold','condition_fingerprint','memory_bytes','maximum_wall_seconds')}
from datetime import datetime,timezone
out['observed_utc']=datetime.now(timezone.utc).isoformat()
qc=b/'controls/windows-measured-count-sdk-native114-queue-a2';queue={}
for n in ('state.json','owner.json','queue-terminal.json','queue-exception.json','previous-science-closure.json'):
 p=qc/n
 if p.exists():queue[n]=json.loads(p.read_bytes())
if 'owner.json' in queue:
 v=queue['owner.json'];h=k.OpenProcess(0x101000,False,v['pid'])
 if h:
  try:
   identity=api.identity(h);queue['actual_supervisor_live']=dict(pid=v['pid'],matching=identity['creation_filetime']==v['creation_filetime'] and os.path.samefile(identity['executable'],v['executable']),running=api.running(h),identity=identity)
  finally:api.close(h)
 else:queue['actual_supervisor_live']=dict(pid=v['pid'],running=False,error=C.get_last_error())
for job in ('windows-measured-count-native-sdk-build-a2','windows-measured-count-native114-a2'):
 for n in ('terminal.json','build-result.json','gate-result.json','exception.json'):
  p=b/'jobs'/job/n
  if p.exists():queue[job+'/'+n]=json.loads(p.read_bytes())
import hashlib
queue['control_records']={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in qc.iterdir() if p.is_file() and p.name in ('supervisor.py','queue.json','prepare-native.py','dispatch.json')}
for role,relative in (('actual_SDK_build','windows-measured-count-native-sdk-build-a2/build-process/owned-process.json'),('actual_native114','windows-measured-count-native114-a2/native-gate/process/owned-process.json')):
 p=b/'jobs'/relative
 if p.exists():
  v=json.loads(p.read_bytes());h=k.OpenProcess(0x101000,False,v['pid'])
  if h:
   try:
    identity=api.identity(h);queue[role]=dict(pid=v['pid'],matching=identity['creation_filetime']==v['creation_filetime'] and os.path.samefile(identity['executable'],v['executable']),running=api.running(h),identity=identity,job_name=v['job_name'])
   finally:api.close(h)
  else:queue[role]=dict(pid=v['pid'],running=False,error=C.get_last_error(),job_name=v['job_name'])
import re
for role,relative in (('SDK_progress','windows-measured-count-native-sdk-build-a2/build-process/stdout.log'),('native114_progress','windows-measured-count-native114-a2/native-gate/process/stdout.log')):
 p=b/'jobs'/relative
 if p.exists():
  with p.open('rb') as f:
   f.seek(max(0,p.stat().st_size-12000));lines=f.read().decode('utf-8',errors='replace').splitlines()
  queue[role]=dict(bytes=p.stat().st_size,selected_progress_lines=[s for s in lines if re.match(r'^(\[\d+/\d+\]|\[ *(RUN|OK|FAILED)|FAILED:|.*: (fatal )?error C\d+)',s)][-12:])
out['engineering_queue']=queue
print(json.dumps(out))
