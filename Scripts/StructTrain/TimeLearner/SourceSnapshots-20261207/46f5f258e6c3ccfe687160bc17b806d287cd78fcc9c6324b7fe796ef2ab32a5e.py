from pathlib import Path
import ctypes as C, ctypes.wintypes as W, importlib.util, json, os, subprocess, sys

base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-measured-count-native-win-a3'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
queue=base/'controls/windows-measured-count-native6-to114-queue-a3'
declaration=json.loads((queue/'queue.json').read_bytes());dispatch=json.loads((queue/'dispatched.json').read_bytes())
assert file_record(queue/'prepare.py')==declaration['preparer']
spec=importlib.util.spec_from_file_location('verified_corrected_native_preparer',queue/'prepare.py')
preparer=importlib.util.module_from_spec(spec);spec.loader.exec_module(preparer)
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
saved=dispatch['queue_owner'];handle=kernel.OpenProcess(0x101000,False,saved['pid'])
if handle:
    try:
        actual=api.identity(handle)
        matching=actual['creation_filetime']==saved['creation_filetime'] and os.path.samefile(actual['executable'],saved['executable'])
        assert not (matching and api.running(handle)),'original_queue_owner_alive_do_not_duplicate_full_group'
        prior_owner=dict(pid=saved['pid'],same_creation=matching,running=api.running(handle))
    finally:api.close(handle)
else:
    error=C.get_last_error();assert error==87
    prior_owner=dict(pid=saved['pid'],absent=True,error=error)
output=base/'jobs/windows-measured-count-native6-a3'
terminal=json.loads((output/'terminal.json').read_bytes());process=json.loads((output/'native-gate/process/result.json').read_bytes())
assert terminal['native_checks_passed'] and process['execution']=='completed' and process['returncode']==0 and process['all_processes_closed']
checks=preparer.module('verified_native_six_kernel',source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
closed=checks.verify_original_kernel(json.loads((output/'native-gate/process/owned-process.json').read_bytes()))
inventory=audit_junit(output/'native-gate/native.xml',declaration['focused_ids'])
assert inventory['observed']==inventory['expected']==6 and not inventory['failed_test_ids']
command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-native6-a3');@{last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
task=json.loads(p.stdout.decode('utf-8-sig'));assert not task['instances'] and task['last_result']==0
logs={}
for name in ('supervisor-stdout.log','supervisor-stderr.log'):
    path=queue/name
    if path.exists():
        raw=path.read_bytes();logs[name]=dict(bytes=len(raw),tail=raw[-3000:].decode('utf-8',errors='replace'))
proof=dict(focused_JUnit=inventory,focused_process=process,focused_kernel=closed,focused_task=task,
           prior_queue_owner=prior_owner,prior_queue_logs=logs,original_six_not_restarted=True)
full=preparer.prepare('full')
receipt=dict(full=full,six_proof=proof,scientific_worker_admitted=False,scientific_Train_started=False,scientific_verdict=None)
path=base/'controls/measured-count-native114-win-a3/six-prerequisite-and-dispatch.json'
assert not path.exists();path.write_bytes((json.dumps(receipt,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps(receipt))
