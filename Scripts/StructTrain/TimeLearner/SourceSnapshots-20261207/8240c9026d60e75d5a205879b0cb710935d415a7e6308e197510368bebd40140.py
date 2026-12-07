from pathlib import Path
import ctypes as C,json,os,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
class Memory(C.Structure):
 _fields_=[('dwLength',C.c_ulong),('dwMemoryLoad',C.c_ulong),('ullTotalPhys',C.c_ulonglong),('ullAvailPhys',C.c_ulonglong),('ullTotalPageFile',C.c_ulonglong),('ullAvailPageFile',C.c_ulonglong),('ullTotalVirtual',C.c_ulonglong),('ullAvailVirtual',C.c_ulonglong),('ullAvailExtendedVirtual',C.c_ulonglong)]
m=Memory();m.dwLength=C.sizeof(m);assert C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m))
r=dict(memory={k:getattr(m,k)for k in ['ullTotalPhys','ullAvailPhys','ullTotalPageFile','ullAvailPageFile']},files={})
c=b/'controls/windows-two-sweep-recognition-at29';d=json.loads((c/'request.json').read_bytes());r['source_bindings']={k:v for k,v in d.items()if k.startswith('source_')or k=='python_root'};r['task']=task('TimeLearner-windows-two-sweep-recognition-at29')
for leaf in ['terminal.json','exception.json','state.json']:
 p=b/'jobs/windows-two-sweep-recognition-at29'/leaf
 if p.is_file():r['files'][leaf]=json.loads(p.read_bytes())
r['controls_children']=[p.name for p in c.iterdir()]
for name in ['baseline','threshold']:
 p=c/name
 if p.is_dir():
  r[name]={}
  for leaf in ['specification.json','runtime.json']:
   q=p/leaf
   if q.is_file():
    v=json.loads(q.read_bytes());r[name][leaf]=v if leaf=='specification.json' else {k:v.get(k)for k in ['executable','windows_source_root','windows_backend','app_ini','source_closure']}
print(json.dumps(r))
