from pathlib import Path
from datetime import datetime, timezone
import ctypes as C, importlib.util, json, os, subprocess, sys, time, traceback
control=Path(sys.argv[1]);declaration=json.loads((control/'queue.json').read_bytes())
source=Path(declaration['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
def write(name,value):
    path=control/name;temporary=path.with_name(path.name+'.new');temporary.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode());os.replace(temporary,path)
def state(value):write('queue-state.json',dict(stage=value,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None))
try:
    assert file_record(control/'supervisor.py')==declaration['supervisor'] and file_record(control/'prepare.py')==declaration['preparer']
    spec=importlib.util.spec_from_file_location('pinned_corrected_native_preparer',control/'prepare.py');preparer=importlib.util.module_from_spec(spec);spec.loader.exec_module(preparer)
    checks=preparer.module('corrected_native_queue_kernel',source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
    api=_Windows();kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=C.c_void_p
    write('queue-owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
    output=Path(declaration['focused_output']);started=time.monotonic();state('waiting-for-six-actual-native-cases-and-kernel-closure')
    while True:
        if (control/'cancel.request').exists():raise RuntimeError('queue_cancelled_existing_native_not_stopped')
        if time.monotonic()-started>10000:raise TimeoutError('targeted_native_wait_budget')
        terminal=output/'terminal.json';result=output/'native-gate/process/result.json'
        if terminal.exists() and result.exists():
            t=json.loads(terminal.read_bytes());r=json.loads(result.read_bytes())
            assert t['native_checks_passed'] is True,'targeted_native_checks_failed_no_full_group_or_Train_started'
            assert r['execution']=='completed' and r['returncode']==0 and r['validity']=='valid' and r['all_processes_closed']
            command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-"+declaration['focused_attempt']+"');@{last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
            p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            task=json.loads(p.stdout.decode('utf-8-sig'))
            if not task['instances']:
                assert task['last_result']==0
                actual=checks.verify_original_kernel(json.loads((output/'native-gate/process/owned-process.json').read_bytes()))
                inventory=audit_junit(output/'native-gate/native.xml',declaration['focused_ids'])
                assert inventory['observed']==6 and not inventory['failed_test_ids']
                write('focused-six-verified.json',dict(kernel=actual,JUnit=inventory,process=file_record(result),task=task));break
        time.sleep(15)
    state('dispatching-complete-corrected-native114')
    full=preparer.prepare('full');write('full-dispatch.json',full)
    write('queue-terminal.json',dict(stage='complete_native114_dispatched_awaiting_results',expected_cpp_tests=114,
        focused_passed=6,scientific_Train_started=False,scientific_worker_admitted=False,scientific_verdict=None))
    state('complete_native114_dispatched_awaiting_results')
except BaseException as error:
    write('queue-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),existing_native_not_restarted=True,scientific_Train_started=False,scientific_verdict=None));raise
