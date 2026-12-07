from pathlib import Path
import ctypes as C,json,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
k=C.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];k.SetPriorityClass.restype=C.c_int
if not k.SetPriorityClass(k.GetCurrentProcess(),0x4000):raise C.WinError(C.get_last_error())
from Scripts.StructTrain.TimeLearner.validation import run_suite
r=run_suite(json.loads((c/'suite.json').read_bytes()),{key:d['fixture']for key in ('TIMELEARNER_ACTUAL_PHYSICAL_STUDY','TIMELEARNER_ITI_SOURCE','TIMELEARNER_PREDECESSOR_SOURCE')},Path(d['output'])/'validation')
raise SystemExit(0 if r['assertion_status']=='passed' else 1)
