from pathlib import Path
import ctypes,json,os,subprocess,sys
base=Path('C:/Projects/TimeLearnerWorker');controls=base/'controls/windows-closed-measured-count-primary-audit-i1'
sys.path.insert(0,str(base/'source-measured-count-native-win-a3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
out=dict(controls=str(controls))
for name in ('queue-state.json','queue-owner.json','source-closure.json','process-result.json','terminal.json','exception.json'):
    path=controls/name
    if path.exists():out[name]=json.loads(path.read_bytes())
api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p]
for name,path in [('queue',controls/'queue-owner.json'),('audit',controls/'process/owned-process.json')]:
    if not path.exists():continue
    saved=json.loads(path.read_bytes());handle=k.OpenProcess(0x101000,False,saved['pid'])
    if handle:
        try:
            actual=api.identity(handle);out[name+'_owner']=dict(pid=saved['pid'],same_creation=actual['creation_filetime']==saved['creation_filetime'],same_executable=os.path.samefile(actual['executable'],saved['executable']),running=api.running(handle))
        finally:k.CloseHandle(handle)
    else:out[name+'_owner']=dict(pid=saved['pid'],open_error=ctypes.get_last_error())
for path in [controls/'stderr.log',base/'jobs/windows-closed-measured-count-primary-audit-i1/validation/unittest.log']:
    if path.exists():
        with path.open('rb') as stream:stream.seek(max(0,path.stat().st_size-14000));out[str(path.relative_to(base))]=stream.read().decode(errors='replace')
print(json.dumps(out))
