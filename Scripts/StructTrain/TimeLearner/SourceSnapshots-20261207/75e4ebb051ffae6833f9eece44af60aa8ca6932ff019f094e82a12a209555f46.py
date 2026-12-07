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
print(json.dumps(out))
