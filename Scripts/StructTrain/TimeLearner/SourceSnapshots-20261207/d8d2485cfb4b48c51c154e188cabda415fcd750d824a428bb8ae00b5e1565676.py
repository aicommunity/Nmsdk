from pathlib import Path
import json,ctypes
b=Path('C:/Projects/TimeLearnerWorker');p=b/'controls/classic-n0-length4-cap8-dp17';r={'exception':json.loads((p/'full-primary-audit-exception.json').read_bytes()),'audit_files':[]}
for f in(p/'audit-process').iterdir():
 if f.is_file()and f.suffix in('.log','.json'):r['audit_files'].append(dict(path=str(f),tail=f.read_text(errors='replace')[-3000:]))
class Mem(ctypes.Structure):_fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),*[(n,ctypes.c_ulonglong)for n in('ullTotalPhys','ullAvailPhys','ullTotalPageFile','ullAvailPageFile','ullTotalVirtual','ullAvailVirtual','ullAvailExtendedVirtual')]]
m=Mem();m.dwLength=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));r['memory']={n:getattr(m,n)for n,_ in m._fields_};s=b/'jobs/classic-n0-length4-cap8-dp17/train/native/train_stopped_state.json';r['source_package_bytes']=s.stat().st_size;print(json.dumps(r))
