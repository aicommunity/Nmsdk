from pathlib import Path
import ctypes as C,json,sys,datetime
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task,_kernel,live
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenJobObjectW.argtypes=[C.c_ulong,C.c_int,C.c_wchar_p];k.OpenJobObjectW.restype=C.c_void_p
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),prior={},current={})
for prefix,name in [('prior','windows-two-sweep-recognition-at29-baseline'),('current','windows-two-sweep-recognition-memory18-az13')]:
 out=b/'jobs'/name
 for leaf in ['process/limits-before-exec.json','process/limits-after.json','process-result.json','terminal.json','exception.json']:
  p=out/leaf
  if p.is_file():
   value=json.loads(p.read_bytes());r[prefix][leaf]=value if leaf!='terminal.json' else {k:value[k]for k in value if k not in ('observations','artifact_records','input_inventory')}
 p=out/'process/owned-process.json'
 if p.is_file():
  owned=json.loads(p.read_bytes());r[prefix]['native_owner']=owned
  handle=k.OpenJobObjectW(4,False,owned['job_name'])
  if handle:
   try:r[prefix]['kernel_job']=dict(limits=api.limits(handle),pids=api.pids(handle))
   finally:api.close(handle)
  else:r[prefix]['kernel_job_open_error']=C.get_last_error()
name='windows-two-sweep-recognition-memory18-az13';r['task']=task('TimeLearner-'+name);c=b/'controls'/name
for leaf in ['queue-owner.json','terminal.json','exception.json']:
 p=c/leaf
 if p.is_file():r['current']['controller/'+leaf]=json.loads(p.read_bytes())
print(json.dumps(r))
