from pathlib import Path
import sys,json,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(base/'source-cross-platform-recognition-images-a2'))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
root=base/'jobs/windows-elder-baseline-threshold-primary-a1';result={}
for leaf in ('controls.json','terminal.json','exception.json','archive-file.json','process-result.json','process/owned-process.json','process/result.json'):
    p=root/leaf
    if p.is_file():result[leaf]=json.loads(p.read_bytes())
p=root/'primary.tar.gz'
if p.is_file():result['archive_current_bytes']=p.stat().st_size
p=root/'process/owned-process.json'
if p.is_file():
    owned=json.loads(p.read_bytes());api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    opened=kernel.OpenJobObjectW;opened.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];opened.restype=W.HANDLE
    handle=opened(4,False,owned['job_name'])
    if handle:
        try:result['kernel_job']={'limits':api.limits(handle),'pids':api.pids(handle)}
        finally:api.close(handle)
    else:result['kernel_job']={'absent':True,'error':C.get_last_error()}
print(json.dumps(result))
