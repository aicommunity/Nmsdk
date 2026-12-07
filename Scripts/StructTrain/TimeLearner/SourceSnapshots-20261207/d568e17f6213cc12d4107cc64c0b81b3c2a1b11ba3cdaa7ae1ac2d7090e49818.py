from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');name='windows-branch-count-two-sweeps-g2';c=b/'controls'/name;o=b/'jobs'/name;v=dict(job=name)
for n in('owner.json','state.json','previous-matrix-closure.json','resource-admission.json','orchestration-terminal.json','orchestration-exception.json'):
 if(c/n).exists():v[n]=json.loads((c/n).read_bytes())
if(o/'terminal.json').exists():v['training_terminal']=json.loads((o/'terminal.json').read_bytes())
if(o/'exception.json').exists():v['training_exception']=json.loads((o/'exception.json').read_bytes())
if(o/'cold-start-comparison.json').exists():v['cold_start_comparison']=json.loads((o/'cold-start-comparison.json').read_bytes())
for phase in('preflight','factor-preflight','train'):
 p=o/phase/'process/owned-process.json'
 if p.exists():v[phase+'_owner']=json.loads(p.read_bytes())
 result=o/phase/'process-result.json'
 if result.exists():v[phase+'_result']=json.loads(result.read_bytes())
import ctypes as C,sys
sys.path.insert(0,str(b/'source-count-two-sweep-win-g2'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenProcess;op.restype=C.c_void_p;op.argtypes=[C.c_ulong,C.c_int,C.c_ulong]
owner=v.get('owner.json')
if owner:
 handle=op(0x1000|0x100000,False,owner['pid'])
 if handle:
  try:
   current=api.identity(handle);v['actual_supervisor_kernel']=dict(pid=owner['pid'],identity=current,identity_matches=current=={key:owner[key]for key in('executable','creation_filetime')},running=api.running(handle))
  finally:api.close(handle)
 else:v['supervisor_kernel_query_error']=C.get_last_error()
native=v.get('train_owner')
if native:
 handle=op(0x1000|0x100000,False,native['pid'])
 if handle:
  try:
   current=api.identity(handle);v['actual_train_kernel']=dict(pid=native['pid'],identity=current,identity_matches=current=={key:native[key]for key in('executable','creation_filetime')},running=api.running(handle))
  finally:api.close(handle)
 else:v['train_kernel_query_error']=C.get_last_error()
p=o/'train/native'
v['closed_raw_trials']=len(list(p.glob('raw-trial-*.json')))
if(o/'preflight-accepted.json').exists():v['effective_preflight_admission']=json.loads((o/'preflight-accepted.json').read_bytes())
print(json.dumps(v))
