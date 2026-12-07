from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,ctypes.wintypes as W,json,os,sys,subprocess
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-measured-count-native-win-a3'
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
def actual(saved):
 h=k.OpenProcess(0x101000,False,saved['pid'])
 if not h:return dict(pid=saved['pid'],exists=False,error=C.get_last_error())
 try:
  current=api.identity(h);return dict(pid=saved['pid'],running=api.running(h),
   matching=current['creation_filetime']==saved['creation_filetime'] and os.path.samefile(current['executable'],saved['executable']),identity=current)
 finally:api.close(h)
name='windows-branch-measured-count-M4-a3';c=b/'controls'/name;v=dict(job=name,observed_utc=datetime.now(timezone.utc).isoformat())
for f in ('owner.json','state.json','native114-admission.json','physical-preflight-admission.json','terminal.json','exception.json'):
 p=c/f
 if p.exists():v[f]=json.loads(p.read_bytes())
if 'owner.json'in v:v['actual_supervisor']=actual(v['owner.json'])
out=b/'jobs'/name
for f in ('terminal.json','exception.json','preflight-accepted.json','train/process-result.json'):
 p=out/f
 if p.exists():v['training/'+f]=json.loads(p.read_bytes())
p=out/'train/process/owned-process.json'
if p.exists():v['actual_native_Train']=actual(json.loads(p.read_bytes()))
v['raw_training_trials']=len(list((out/'train/native').glob('raw-trial-*.json')))
print(json.dumps(v))
