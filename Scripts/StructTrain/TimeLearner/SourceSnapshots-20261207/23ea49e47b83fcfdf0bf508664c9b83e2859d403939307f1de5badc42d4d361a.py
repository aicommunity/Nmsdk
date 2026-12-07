import ctypes as C
from ctypes import wintypes as W
from datetime import datetime,timezone
import json,os,shutil
class Memory(C.Structure):
    _fields_=[('length',W.DWORD),('load',W.DWORD),*[(name,C.c_ulonglong) for name in
        ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]]
api=C.WinDLL('kernel32',use_last_error=True)
api.GlobalMemoryStatusEx.argtypes=[C.POINTER(Memory)];api.GlobalMemoryStatusEx.restype=W.BOOL
memory=Memory();memory.length=C.sizeof(memory)
if not api.GlobalMemoryStatusEx(C.byref(memory)):raise C.WinError(C.get_last_error())
available=int(memory.available_physical)
print(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),cpu_logical_processors=os.cpu_count(),
    available_physical_bytes=available,total_physical_bytes=int(memory.total_physical),
    disk_free_bytes=shutil.disk_usage('C:/Projects/TimeLearnerWorker').free,
    candidate_validation_memory_bytes=2*1024**3,
    capacity_for_short_low_priority_non_native_validation=available>=6*1024**3 and os.cpu_count()>=4,
    no_process_started=True,no_existing_worker_changed=True)))
