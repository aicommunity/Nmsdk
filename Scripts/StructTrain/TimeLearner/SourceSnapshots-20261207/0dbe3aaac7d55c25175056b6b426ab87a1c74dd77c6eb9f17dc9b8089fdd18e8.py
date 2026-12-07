from pathlib import Path
import json,shutil,ctypes
r=dict()
class MEMORYSTATUSEX(ctypes.Structure):
 _fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
m=MEMORYSTATUSEX();m.dwLength=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));r['available_ram']=m.ullAvailPhys;r['disk_free']=shutil.disk_usage('C:/Projects/TimeLearnerWorker').free
root=Path('//10.245.1.12/Nmsdk-StructTrainExpArchive')
try:
 marker=json.loads((root/'archive.root.json').read_bytes());r['archive_marker']=marker
 manifest=root/'objects/sha256/e9/e9bba1e4e58efccdb11abf7140aa51e48b35fab6a9444db27c96a7157200206b';data=json.loads(manifest.read_bytes());r['bundle_keys']=list(data);r['bundle_member_count']=len(data.get('members',{}));r['source_members']=[dict(path=k,record=v) for k,v in data.get('members',{}).items() if k.endswith('train_stopped_state.json')]
except Exception as error:r['archive_access_error']=type(error).__name__+': '+str(error)
print(json.dumps(r))
