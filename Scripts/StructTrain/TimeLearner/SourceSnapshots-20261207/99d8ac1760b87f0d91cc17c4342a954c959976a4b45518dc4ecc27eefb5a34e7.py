from pathlib import Path
import json,sys,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(base/'source-cross-platform-recognition-images-a2'))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
root=base/'jobs/windows-elder-fixed-threshold8-a1';result={};api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
for name in ('controls.json','declaration.json','launch-intent.json','prepared.json','terminal.json','exception.json','observations-readback.json'):
    p=root/name
    if p.is_file():result[name]=json.loads(p.read_bytes())
p=root/'metrics.json'
if p.is_file():
    value=json.loads(p.read_bytes());result['metrics.json']={k:value[k] for k in ('validity','reason','pooled_counts','effective_threshold','model_revision','training_completed','criterion','trials') if k in value}
for phase in ('prepare','native','audit'):
    folder=root/(phase+'-process');record={};p=folder/'owned-process.json'
    if not p.is_file():continue
    owned=json.loads(p.read_bytes());record['binding']={k:owned[k] for k in ('pid','creation_filetime','job_name')}
    for name in ('result.json','stdout.log','stderr.log'):
        p=folder/name
        if p.is_file():
            if name.endswith('.json'):record[name]=json.loads(p.read_bytes())
            else:
                with p.open('rb') as f:f.seek(max(0,p.stat().st_size-1800));record[name]={'bytes':p.stat().st_size,'tail':f.read(1800).decode('utf-8',errors='replace')}
    oj=kernel.OpenJobObjectW;oj.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];oj.restype=W.HANDLE;h=oj(4,False,owned['job_name'])
    if h:
        try:record['kernel_job']={'limits':api.limits(h),'pids':api.pids(h)}
        finally:api.close(h)
    else:record['kernel_job']={'absent':True,'error':C.get_last_error()}
    op=kernel.OpenProcess;op.argtypes=[W.DWORD,W.BOOL,W.DWORD];op.restype=W.HANDLE;h=op(0x100000|0x1000,False,owned['pid'])
    if h:
        try:record['kernel_process']={'identity':api.identity(h),'running':api.running(h)}
        finally:api.close(h)
    else:record['kernel_process']={'absent':True,'error':C.get_last_error()}
    result[phase]=record
print(json.dumps(result))
