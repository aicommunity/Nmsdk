from pathlib import Path
from datetime import datetime, timezone
import ctypes as C
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode = True
c = Path(sys.argv[1])
d = json.loads((c/'queue.json').read_bytes())
source = Path(d['source'])
sys.path.insert(0, str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

def write(name, value):
    with (c/name).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')

def state(stage):
    (c/'state.json').write_text(json.dumps(dict(stage=stage,
        observed_utc=datetime.now(timezone.utc).isoformat(), scientific_verdict=None), indent=2)+'\n')

def tasks():
    script = "$s=New-Object -ComObject Schedule.Service;$s.Connect();@($s.GetFolder([string][char]92).GetTasks(0)|Where-Object {$_.Name -like 'TimeLearner-*'}|ForEach-Object {@{name=$_.Name;state=$_.State;instances=$_.GetInstances(0).Count}})|ConvertTo-Json -Compress"
    p = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
        capture_output=True, timeout=30, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    value = json.loads(p.stdout.decode('utf-8-sig'))
    return value if isinstance(value, list) else [value]

def run(name, command, timeout):
    state(name)
    with (c/(name+'-stdout.log')).open('xb') as out, (c/(name+'-stderr.log')).open('xb') as err:
        p = subprocess.run(command, cwd=source, stdout=out, stderr=err, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', GIT_TERMINAL_PROMPT='0',
                GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0'))
    write(name+'-process.json', dict(returncode=p.returncode, process_returned=True,
        numerical_test_acceptance_claimed=False, scientific_verdict=None))
    if p.returncode:
        raise RuntimeError(name+'_failed_with_original_output_preserved')

try:
    api = _Windows()
    k = C.WinDLL('kernel32')
    k.GetCurrentProcess.restype = C.c_void_p
    write('owner.json', dict(pid=os.getpid(), **api.identity(k.GetCurrentProcess())))
    assert file_record(c/'supervisor.py')['sha256'] == d['supervisor_sha256']
    assert file_record(c/'prepare-native.py')['sha256'] == d['native_preparer_sha256']
    assert file_record(Path(d['build_specification'])) == d['build_specification_record']
    auditor = source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py'
    assert file_record(auditor) == d['kernel_auditor']
    module = importlib.util.spec_from_file_location('science_before_build_closure', auditor)
    checks = importlib.util.module_from_spec(module)
    module.loader.exec_module(checks)
    state('waiting-for-existing-27-trial-science-and-task-closure')
    started = time.monotonic()
    previous = Path(d['previous_output'])
    while True:
        if (c/'cancel.request').exists():
            raise RuntimeError('queue_cancelled_without_stopping_prior_science')
        if time.monotonic()-started > 10800:
            raise TimeoutError('previous_science_closure_wait_budget')
        active = [t for t in tasks() if t['instances'] and t['name'] != d['task_name']]
        result_path = previous/'process-result.json'
        terminal_path = previous/'terminal.json'
        if not active and result_path.exists() and terminal_path.exists():
            result = json.loads(result_path.read_bytes())
            if result['all_processes_closed']:
                kernel = checks.verify_original_kernel(json.loads((previous/'process/owned-process.json').read_bytes()))
                write('previous-science-closure.json', dict(raw_result=file_record(result_path),
                    terminal=file_record(terminal_path), original_result=result, kernel=kernel,
                    original_scientific_outcome_unchanged=True))
                break
        time.sleep(20)
    memory = api.Memory()
    memory.length = C.sizeof(memory)
    api.check(api.memory_status(C.byref(memory)))
    assert memory.available_physical > 6*1024**3, 'insufficient_available_physical_memory'
    worker = source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py'
    assert file_record(worker) == d['build_worker']
    run('fresh-sdk-build', [sys.executable, '-B', '-X', 'utf8', str(worker),
        '--specification', d['build_specification']], 9000)
    build = Path(d['build_output'])
    terminal = json.loads((build/'terminal.json').read_bytes())
    original = json.loads((build/'build-result.json').read_bytes())
    assert terminal['build_accepted'] and original['execution'] == 'completed'
    assert original['validity'] == 'valid' and original['returncode'] == 0 and original['all_processes_closed']
    checks.verify_original_kernel(json.loads((build/'build-process/owned-process.json').read_bytes()))
    run('prepare-native114-from-accepted-build', [sys.executable, '-B', '-X', 'utf8',
        str(c/'prepare-native.py')], 900)
    prepared = json.loads(Path(d['prepared_native']).read_bytes())
    assert prepared['prepared'] and not prepared['started'] and prepared['expected_cpp_tests'] == 114
    assert prepared['source_commit'] == d['root']
    native = Path(prepared['controls'])/'specification.json'
    validator = source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/validate-native.py'
    assert file_record(validator) == d['native_worker']
    run('native114', [sys.executable, '-B', '-X', 'utf8', str(validator), '--specification', str(native)], 9000)
    accepted = json.loads((Path(d['native_output'])/'terminal.json').read_bytes())
    assert accepted['native_checks_passed'] and not accepted['scientific_worker_admitted']
    write('queue-terminal.json', dict(execution='completed', native_checks_passed=True,
        expected_cpp_tests=114, root=d['root'], previous_science_preserved=True,
        scientific_worker_admitted=False, algorithm_AB_comparison_completed=False,
        scientific_verdict=None))
    state('completed-native114-awaiting-evidence-review-and-comparable-training')
except BaseException as error:
    write('queue-exception.json', dict(reason=str(error), traceback=traceback.format_exc(),
        prior_science_not_restarted=True, scientific_verdict=None))
    raise
