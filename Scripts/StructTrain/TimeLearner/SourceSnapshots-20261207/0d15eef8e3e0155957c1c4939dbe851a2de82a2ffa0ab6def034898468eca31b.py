from pathlib import Path
from datetime import datetime, timezone
import ctypes as C, gzip, hashlib, importlib.util, json, os, shutil, subprocess, sys

BASE=Path('C:/Projects/TimeLearnerWorker')
SOURCE=BASE/'source-measured-count-native-win-a3'
COMMIT='80330fc51c4713c7bd1936be98e43ec0217b2337'
AUDIT=BASE/'jobs/windows-measured-count-native-closed-build-audit-a2'
ORIGINAL=BASE/'jobs/windows-measured-count-native-sdk-build-a3'
QUEUE=BASE/'controls/windows-measured-count-native6-to114-queue-a3'
sys.dont_write_bytecode=True
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')

def raw(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
def read(path):return json.loads(path.read_bytes())
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def git(path,*arguments,data=None):
    return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(path),*arguments],
        input=data,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,env=ENV)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def init(path,message):
    git(path,'init','-q')
    for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(path,'config',key,value)
    (path/'.gitattributes').write_bytes(b'* -text\n')
    git(path,'add','-f','.');git(path,'commit','-qm',message)
    return git(path,'rev-parse','HEAD').decode().strip()

def prepare(selection):
    assert selection in ('six','full') and git(SOURCE,'rev-parse','HEAD').decode().strip()==COMMIT
    sys.path.insert(0,str(SOURCE))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    profile=SOURCE/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
    checks=module('corrected_native_closed_kernel',profile/'audit-closed-build.py')
    proof=read(AUDIT/'audit.json');terminal=read(AUDIT/'terminal.json');original=read(ORIGINAL/'build-result.json')
    assert terminal['audit_passed'] and terminal['original_build_outcome_unchanged']
    assert proof['source_commit']==COMMIT and proof['verified_source_files']==5138
    assert proof['original_build_accepted'] is False and proof['original_execution']=='descendants_remaining'
    assert original['all_processes_closed'] and original['returncode']==0 and original['execution']=='descendants_remaining'
    assert read(ORIGINAL/'terminal.json')['build_accepted'] is False
    kernel=checks.verify_original_kernel(read(ORIGINAL/'build-process/owned-process.json'))
    assert source_closure(SOURCE)==proof['source_closure']
    helper=module('corrected_native_sdk_helpers',profile/'sdk-build.py')
    build=read(ORIGINAL/'specification.json');runtime=Path(build['runtime_root'])
    with gzip.open(AUDIT/'runtime-files.json.gz','rb') as stream:inventory=json.load(stream)
    assert helper.inventory(runtime)==inventory and all(file_record(runtime/name)==value for name,value in proof['targets'].items())
    api=_Windows();memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
    assert memory.available_physical>9*1024**3 and shutil.disk_usage(BASE).free>12*1024**3
    cohort=read(BASE/'controls/measured-count-native-win-a3/cohort.json');all_ids=cohort['expected_test_ids']
    assert len(all_ids)==len(set(all_ids))==114
    old=read(BASE/'controls/terminal-physical-data8-win-a4/cohort.json')['expected_test_ids'];assert len(old)==86 and set(old)<=set(all_ids)
    focused=[identity for identity in all_ids if identity.startswith('NativeMeasuredCount/') or 'N0FreshRepeatCaptureSearchFinal2000' in identity]
    assert len(focused)==6 and sum(i.startswith('NativeMeasuredCount/') for i in focused)==4
    ids=focused if selection=='six' else all_ids
    count='6' if selection=='six' else '114'
    attempt='windows-measured-count-native'+count+'-a3'
    controls=BASE/('controls/measured-count-native'+count+'-win-a3');output=BASE/'jobs'/attempt
    assert all(not path.exists() for path in (controls,output,BASE/'requests'/attempt))
    specification=read(BASE/'requests/windows-rejected-search-diagnostic19-a1/specification.json')
    specification.update(source_root=str(SOURCE),source_commit=COMMIT,closed_build_audit=str(AUDIT),runtime_root=str(runtime),
        cmake_cache=str(Path(build['build_root'])/'CMakeCache.txt'),output_root=str(output),expected_test_ids=ids,maximum_wall_seconds=7200,
        worker_sha256=digest(profile/'validate-native.py'),audit_records={p.name:digest(p) for p in AUDIT.iterdir() if p.is_file()},
        process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32))
    controls.mkdir();(controls/'specification.json').write_bytes(raw(specification))
    (controls/'cohort.json').write_bytes(raw(dict(expected_test_ids=ids,parent_full_cohort=all_ids,selection=selection,source_commit=COMMIT)))
    (controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
    (controls/'SCOPE.txt').write_bytes(b'Corrected actual native checks from independently audited SDK A3. Original build rejection is retained. No worker/scientific admission is inferred from compilation. Six targeted cases precede the complete declared114 cohort; all source/runtime identities remain pinned.\n')
    commit=init(controls,'Pin corrected measured-count actual native '+count+' checks')
    blob=git(SOURCE,'hash-object','-w','--stdin',data=raw(specification)).decode().strip()
    assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
    command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(profile/'launch-sdk-build.ps1'),
        '-ToolRoot',str(SOURCE),'-ToolCommit',COMMIT,'-SpecificationBlob',blob,'-Attempt',attempt,'-WorkerName','validate-native.py']
    process=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,env=ENV)
    if process.returncode:raise RuntimeError('corrected_native_dispatch_failed:'+process.stderr.decode('utf-8',errors='replace')[-1200:])
    dispatch=json.loads(process.stdout.decode('utf-8-sig'))
    result=dict(started=True,selection=selection,attempt=attempt,source_commit=COMMIT,controls=str(controls),controls_commit=commit,
        specification_blob=blob,expected_test_ids=ids,expected_cpp_tests=len(ids),dispatch=dispatch,kernel=kernel,
        original_build_accepted=False,original_execution='descendants_remaining',scientific_worker_admitted=False,scientific_verdict=None)
    (controls/'dispatched.json').write_bytes(raw(result))
    return result

DRIVER=r'''from pathlib import Path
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
'''

def start():
    from datetime import datetime, timezone
    assert not QUEUE.exists()
    QUEUE.mkdir();(QUEUE/'prepare.py').write_bytes(Path(__file__).read_bytes());(QUEUE/'supervisor.py').write_bytes(DRIVER.encode())
    # Declare the exact focused IDs independently of the eventual test outcome.
    cohort=read(BASE/'controls/measured-count-native-win-a3/cohort.json')['expected_test_ids']
    ids=[i for i in cohort if i.startswith('NativeMeasuredCount/') or 'N0FreshRepeatCaptureSearchFinal2000' in i]
    assert len(ids)==6
    sys.path.insert(0,str(SOURCE))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    declaration=dict(kind='corrected_measured_count_six_then_full_native_gate',schema_version=1,source=str(SOURCE),source_commit=COMMIT,
        focused_attempt='windows-measured-count-native6-a3',focused_output=str(BASE/'jobs/windows-measured-count-native6-a3'),
        focused_ids=ids,full_expected_test_ids=cohort,supervisor=file_record(QUEUE/'supervisor.py'),preparer=file_record(QUEUE/'prepare.py'))
    (QUEUE/'queue.json').write_bytes(raw(declaration));commit=init(QUEUE,'Queue complete114 only after actual corrected six and kernel closure')
    focused=prepare('six')
    with (QUEUE/'supervisor-stdout.log').open('xb') as out,(QUEUE/'supervisor-stderr.log').open('xb') as err:
        process=subprocess.Popen([sys.executable,'-B','-X','utf8',str(QUEUE/'supervisor.py'),str(QUEUE)],cwd=SOURCE,
            stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=ENV,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.DETACHED_PROCESS|subprocess.CREATE_NO_WINDOW)
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    from ctypes import wintypes as W
    kernel=C.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
    handle=kernel.OpenProcess(0x101000,False,process.pid);assert handle
    api=_Windows()
    try:owner=dict(pid=process.pid,**api.identity(handle));assert api.running(handle)
    finally:api.close(handle)
    receipt=dict(focused=focused,queue=str(QUEUE),queue_commit=commit,queue_owner=owner,
        automatic_full114_requires_all_six_pass_and_actual_closure=True,scientific_Train_started=False,scientific_verdict=None)
    (QUEUE/'dispatched.json').write_bytes(raw(receipt));print(json.dumps(receipt))

if __name__=='__main__':start()
