from pathlib import Path
from datetime import datetime, timezone
import ctypes as C, ctypes.wintypes as W, json, os, sys
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-measured-count-native-win-a3'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
def actual(saved):
    handle=kernel.OpenProcess(0x101000,False,saved['pid'])
    if not handle:return dict(pid=saved['pid'],running=False,error=C.get_last_error())
    try:
        identity=api.identity(handle)
        return dict(pid=saved['pid'],running=api.running(handle),
                    matching=identity['creation_filetime']==saved['creation_filetime'] and os.path.samefile(identity['executable'],saved['executable']),identity=identity)
    finally:api.close(handle)
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(),jobs={})
for count in (6,114):
    output=base/('jobs/windows-measured-count-native'+str(count)+'-a3')
    controls=base/('controls/measured-count-native'+str(count)+'-win-a3')
    row=dict(output_exists=output.exists())
    for name in ('terminal.json','exception.json','gate-result.json','native-gate/process/result.json'):
        path=output/name
        if path.exists():row[name]=json.loads(path.read_bytes())
    path=output/'native-gate/process/owned-process.json'
    if path.exists():
        saved=json.loads(path.read_bytes());row['actual_native']=actual(saved);row['saved_native_binding']=saved
    path=output/'native-gate/native.xml'
    if path.exists():
        ids=json.loads((controls/'cohort.json').read_bytes())['expected_test_ids']
        row['JUnit']=audit_junit(path,ids)
    result['jobs'][str(count)]=row
queue=base/'controls/windows-measured-count-native6-to114-queue-a3';row={}
for name in ('queue-owner.json','queue-state.json','queue-terminal.json','queue-exception.json','focused-six-verified.json','full-dispatch.json'):
    path=queue/name
    if path.exists():row[name]=json.loads(path.read_bytes())
if 'queue-owner.json' in row:row['actual_queue_owner']=actual(row['queue-owner.json'])
result['queue']=row
print(json.dumps(result))
