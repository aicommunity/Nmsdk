from pathlib import Path
import ctypes,json,os,sys
base=Path('C:/Projects/TimeLearnerWorker');controls=base/'controls/windows-frozen-iti-design-validation-a3'
sys.path.insert(0,str(base/'source-frozen-iti-design-win-a2'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
out=dict(controls=str(controls))
for name in ('terminal.json','exception.json','process-result.json'):
    path=controls/name
    if path.exists():out[name]=json.loads(path.read_bytes())
owner=controls/'process/owned-process.json'
if owner.exists():
    saved=json.loads(owner.read_bytes());api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=k.OpenProcess(0x101000,False,saved['pid'])
    if handle:
        try:
            actual=api.identity(handle)
            out['owner']=dict(pid=saved['pid'],same_creation=actual['creation_filetime']==saved['creation_filetime'],
                same_executable=os.path.samefile(actual['executable'],saved['executable']),running=api.running(handle))
        finally:k.CloseHandle(handle)
    else:out['owner']=dict(pid=saved['pid'],open_error=ctypes.get_last_error())
for path in [controls/'stdout.log',controls/'stderr.log',base/'jobs/windows-frozen-iti-design-validation-a3/validation/unittest.log']:
    if path.exists():
        with path.open('rb') as stream:
            stream.seek(max(0,path.stat().st_size-16000));out[str(path.relative_to(base))]=stream.read().decode(errors='replace')
print(json.dumps(out))
