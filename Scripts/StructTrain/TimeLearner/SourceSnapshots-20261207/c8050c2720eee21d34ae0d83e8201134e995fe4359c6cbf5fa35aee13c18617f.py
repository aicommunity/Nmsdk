from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,ctypes.wintypes as W,json,os,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-native-win-a3';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
o=b/'jobs/windows-measured-count-native-sdk-build-a3';c=b/'controls/windows-measured-count-sdk-build-queue-a3'
out=dict(observed_utc=datetime.now(timezone.utc).isoformat())
for key,p in [('queue-state',c/'queue-state.json'),('queue-exception',c/'queue-exception.json'),('queue-terminal',c/'queue-terminal.json'),('build-result',o/'build-result.json'),('terminal',o/'terminal.json')]:
 if p.exists():out[key]=json.loads(p.read_bytes())
p=o/'build-process/owned-process.json'
if p.exists():
 saved=json.loads(p.read_bytes());api=_Windows();k=C.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 h=k.OpenProcess(0x101000,False,saved['pid'])
 if h:
  try:
   actual=api.identity(h);out['actual_build']=dict(pid=saved['pid'],running=api.running(h),matching=actual['creation_filetime']==saved['creation_filetime'] and os.path.samefile(actual['executable'],saved['executable']),identity=actual,job_name=saved['job_name'])
  finally:api.close(h)
 else:out['actual_build']=dict(pid=saved['pid'],running=False,error=C.get_last_error(),job_name=saved['job_name'])
print(json.dumps(out))
