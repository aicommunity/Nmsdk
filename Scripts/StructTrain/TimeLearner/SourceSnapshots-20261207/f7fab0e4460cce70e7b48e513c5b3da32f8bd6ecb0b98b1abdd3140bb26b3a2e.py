from pathlib import Path
from datetime import datetime,timezone
import ast,base64,ctypes as C,hashlib,json,os,shutil,subprocess,sys

B=Path('C:/Projects/TimeLearnerWorker')
SOURCE=B/'source-delay-candidate-native-win-av3'
ROOT='a303fbacb42e860a6298944151f0674ff447dda3'
CONTROL=B/'controls/windows-delay-closed-audit-native132-queue-av26'
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True

def raw(v):return (json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
def read(p):return json.loads(Path(p).read_bytes())
def git(p,*args,data=None):
    return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(p),*args],input=data,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,env=ENV)

DRIVER=r'''from pathlib import Path
import ctypes as C,datetime,hashlib,importlib.util,json,os,shutil,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());b=Path(d['base']);source=Path(d['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
def raw(v):return (json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
def read(p):return json.loads(Path(p).read_bytes())
def digest(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(name,v):
    p=c/name;assert not p.exists(),name;p.write_bytes(raw(v))
def state(stage):
    p=c/'state.json';tmp=c/'state.pending.json';tmp.write_bytes(raw(dict(stage=stage,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None)));os.replace(tmp,p)
def git(p,*args,data=None):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(p),*args],input=data,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,env=env)
def module(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def seal(name):
    git(c,'add','--',name);git(c,'commit','-qm','Pin immutable '+name+' before production worker dispatch')
    body=(c/name).read_bytes();blob=git(source,'hash-object','-w','--stdin',data=body).decode().strip()
    assert blob==git(c,'rev-parse','HEAD:'+name).decode().strip();return blob
def launch(name,worker,blob):
    command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(profile/'launch-sdk-build.ps1'),'-ToolRoot',str(source),'-ToolCommit',d['root'],'-SpecificationBlob',blob,'-Attempt',name,'-WorkerName',worker]
    p=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,env=env)
    if p.returncode:raise RuntimeError('production_worker_launch_failed:'+p.stderr.decode(errors='replace')[-1500:])
    v=json.loads(p.stdout.decode('utf-8-sig'));write(name+'-dispatch.json',v);return v
def wait_terminal(name,maximum):
    begun=time.monotonic();output=b/'jobs'/name
    while True:
        if(c/'cancel.request').exists():raise RuntimeError('queue_cancelled_existing_workers_not_stopped')
        if time.monotonic()-begun>maximum:raise TimeoutError('observation_wait_expired_do_not_restart:'+name)
        if(output/'terminal.json').is_file():
            t=task('TimeLearner-'+name)
            if t['instances']==0 and t['state']==3:return read(output/'terminal.json'),t
        time.sleep(15)
try:
    api,k=_kernel();kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=C.c_void_p
    write('owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
    assert digest(c/'supervisor.py')==d['supervisor_sha256'] and git(source,'rev-parse','HEAD').decode().strip()==d['root']
    cohort=read(c/'cohort.json');ids=cohort['expected_test_ids'];assert len(ids)==len(set(ids))==132 and sum(i.startswith('TimeLearnerDelayOwnership/')for i in ids)==18
    checks=module('pinned_closed_build_checks',profile/'audit-closed-build.py')
    original=Path(d['original']);result=read(original/'build-result.json')
    assert result['all_processes_closed'] and result['returncode']==0 and result['execution']=='descendants_remaining' and result['validity']=='valid'
    assert read(original/'terminal.json')['build_accepted'] is False
    checks.verify_original_kernel(read(original/'build-process/owned-process.json'))
    state('waiting-for-frozen-Branch-whole-process-closure');begun=time.monotonic();branch=Path(d['Branch_controls']);output=Path(d['Branch_output'])
    while True:
        if(c/'cancel.request').exists():raise RuntimeError('queue_cancelled_science_not_stopped')
        if time.monotonic()-begun>14400:raise TimeoutError('Branch_observation_wait_expired_no_restart')
        terminal=branch/'orchestration-terminal.json';error=branch/'orchestration-exception.json'
        if terminal.is_file()or error.is_file():
            t=task(d['Branch_task']);owner=read(branch/'owner.json')
            if t['state']==3 and t['instances']==0 and live(api,k,owner) is False:
                native=read(output/'process-result.json');assert native['all_processes_closed']
                native_kernel=checks.verify_original_kernel(read(output/'process/owned-process.json'))
                prepared=read(branch/'prepare-result.json');assert prepared['all_processes_closed']
                prep_kernel=checks.verify_original_kernel(read(branch/'prepare-process/owned-process.json'))
                write('Branch-closure.json',dict(task=t,owner_absent=True,native=native_kernel,preparation=prep_kernel,scientific_terminal=file_record(terminal)if terminal.is_file()else None,scientific_exception=file_record(error)if error.is_file()else None,Branch_result_not_used_to_select_native_test_cohort=True));break
        time.sleep(15)
    memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
    assert memory.available_physical>9*1024**3 and shutil.disk_usage(b).free>6*1024**3,'insufficient_actual_resources'
    spec=read(original/'specification.json');runtime=Path(spec['runtime_root']);audit_name='windows-delay-candidate-closed-build-audit-av26';audit=b/'jobs'/audit_name
    names=('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe')
    audit_spec=dict(kind='timelearner_closed_windows_build_audit',schema_version=1,source_root=str(source),original_build_output=str(original),runtime_root=str(runtime),installed_dependencies=spec['installed_dependencies'],output_root=str(audit),source_commit=d['root'],namespace_git_blob=spec['namespace_git_blob'],expected_source_files=5173,worker_sha256=digest(profile/'audit-closed-build.py'),original_records={p.relative_to(original).as_posix():digest(p)for p in original.rglob('*')if p.is_file()},expected_targets={n:digest(runtime/n)for n in names})
    write('audit-specification.json',audit_spec);blob=seal('audit-specification.json');state('running-production-closed-build-artifact-audit');launch(audit_name,'audit-closed-build.py',blob)
    t,task_state=wait_terminal(audit_name,4200);assert t['audit_passed'] is True and t['original_build_outcome_unchanged'] is True and task_state['last_result']==0,'closed_artifact_audit_failed'
    proof=read(audit/'audit.json');assert proof['verified_source_files']==5173 and proof['source_commit']==d['root'] and proof['compiled_tests_executed'] is False
    assert proof['source_closure']==source_closure(source)
    write('audit-verified.json',dict(task=task_state,audit=file_record(audit/'audit.json'),terminal=file_record(audit/'terminal.json'),original_build_accepted=False,original_execution='descendants_remaining'))
    native_name='windows-delay-candidate-native132-av26';native=b/'jobs'/native_name
    native_spec=dict(kind='timelearner_windows_native_validation',schema_version=1,source_root=str(source),source_commit=d['root'],runtime_root=str(runtime),closed_build_audit=str(audit),output_root=str(native),cmake_cache=str(Path(spec['build_root'])/'CMakeCache.txt'),expected_test_ids=ids,maximum_wall_seconds=7200,worker_sha256=digest(profile/'validate-native.py'),audit_records={p.name:digest(p)for p in audit.iterdir()if p.is_file()},process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32))
    write('native-specification.json',native_spec);blob=seal('native-specification.json');state('running-production-native132-without-scientific-admission');launch(native_name,'validate-native.py',blob)
    t,task_state=wait_terminal(native_name,9000);process=read(native/'native-gate/process/result.json');assert process['all_processes_closed']
    closed=checks.verify_original_kernel(read(native/'native-gate/process/owned-process.json'))
    junit=audit_junit(native/'native-gate/native.xml',ids)
    final=dict(kind='timelearner_Delay_candidate_closed_build_and_actual132',schema_version=1,native_checks_passed=t['native_checks_passed'],task=task_state,JUnit=junit,native_process=process,kernel=closed,closed_artifact_audit_passed=True,original_build_accepted=False,original_build_outcome_unchanged=True,source_root=d['root'],PulseLib='01eed43124e6dbb424c192d7a5b2045c1d4a22cf',declared_cpp_cases=132,scientific_models_executed=False,scientific_worker_admitted=False,scientific_verdict=None)
    write('terminal.json',final);state('completed-native132'if t['native_checks_passed']else'failed-native132-with-actual-evidence')
except BaseException as e:
    write('exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_existing_native_or_science_restarted=True,scientific_verdict=None));raise
'''

def main():
    assert not CONTROL.exists()
    sys.path.insert(0,str(SOURCE))
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
    api,k=_kernel();prior=B/'controls/windows-delay-closed-audit-native132-queue-av21'
    assert live(api,k,read(prior/'owner.json')) is False,'prior_queue_still_live'
    assert not (prior/'exception.json').exists() and not (prior/'terminal.json').exists()
    for name in ('windows-delay-candidate-closed-build-audit-av21','windows-delay-candidate-native132-av21'):
        assert not (B/'requests'/name).exists() and not (B/'jobs'/name).exists(),'prior_queue_already_started_work'
    assert git(SOURCE,'rev-parse','HEAD').decode().strip()==ROOT
    sys.path.insert(0,str(SOURCE))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
    ast.parse(DRIVER)
    cohort=(B/'controls/delay-candidate-native-win-av3/cohort.json').read_bytes();ids=json.loads(cohort)['expected_test_ids'];assert len(ids)==len(set(ids))==132
    original=B/'jobs/windows-delay-candidate-native-sdk-build-av3';result=read(original/'build-result.json');assert result['all_processes_closed'] and result['returncode']==0 and result['execution']=='descendants_remaining'
    CONTROL.mkdir();(CONTROL/'supervisor.py').write_bytes(DRIVER.encode());(CONTROL/'prepare.py').write_bytes(Path(__file__).read_bytes());(CONTROL/'cohort.json').write_bytes(cohort)
    declaration=dict(kind='timelearner_Delay_actual132_after_frozen_Branch_queue',schema_version=1,base=str(B),source=str(SOURCE),root=ROOT,original=str(original),Branch_controls=str(B/'controls/windows-branch-matched-duration-holdout-av9'),Branch_output=str(B/'jobs/windows-branch-matched-duration-holdout-av9'),Branch_task='TimeLearner-windows-branch-matched-duration-holdout-av9',supervisor_sha256=file_record(CONTROL/'supervisor.py')['sha256'],declared_cpp_cases=132,no_Train_or_existing_process_restarted=True)
    (CONTROL/'declaration.json').write_bytes(raw(declaration));(CONTROL/'.gitattributes').write_bytes(b'* -text\n');(CONTROL/'.gitignore').write_bytes(b'*.log\n*.bundle\nowner.json\nstate*.json\nexception.json\nterminal.json\nBranch-closure.json\naudit-verified.json\n*-dispatch.json\ndispatched.json\n')
    git(CONTROL,'init','-q')
    for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(CONTROL,'config',key,value)
    line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(CONTROL/'supervisor.py'),str(CONTROL)])
    (CONTROL/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(CONTROL/'stdout.log')+'" 2>"'+str(CONTROL/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
    task_name='TimeLearnerQueue-delay-native132-av26'
    register=r'''$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92)
$name='TimeLearnerQueue-delay-native132-av26';foreach($t in $f.GetTasks(0)){if($t.Name -eq $name){throw 'Task already exists'}}
$d=$s.NewTask(0);$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$d.Principal.UserId=$user;$d.Principal.LogonType=2;$d.Principal.RunLevel=0
$d.Settings.Enabled=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.ExecutionTimeLimit='PT9H';$d.Settings.MultipleInstances=2
$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$a=$d.Actions.Create(0);$a.Path='C:\Windows\System32\cmd.exe';$a.Arguments='/d /c "C:\Projects\TimeLearnerWorker\controls\windows-delay-closed-audit-native132-queue-av26\launch.cmd"';$a.WorkingDirectory='C:\Projects\TimeLearnerWorker'
$t=$f.RegisterTaskDefinition($name,$d,2,$user,$null,2,$null)
[IO.File]::WriteAllText('C:\Projects\TimeLearnerWorker\controls\windows-delay-closed-audit-native132-queue-av26\task.xml',$t.Xml,[Text.UTF8Encoding]::new($false))
@{registered=$true;task=$name}|ConvertTo-Json -Compress
'''
    (CONTROL/'register.ps1').write_text(register,encoding='utf-8-sig',newline='\n')
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(CONTROL/'register.ps1')],capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    assert p.returncode==0,p.stderr.decode(errors='replace')[-1500:]
    git(CONTROL,'add','-f','.');git(CONTROL,'commit','-qm','Queue production audit and native132 with a persistent Scheduled Task after frozen Branch closure')
    commit=git(CONTROL,'rev-parse','HEAD').decode().strip();git(CONTROL,'bundle','create',str(CONTROL/'initial-controls.bundle'),'--all')
    run="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearnerQueue-delay-native132-av26');$i=$t.Run($null);@{task=$t.Name;instance=$i.InstanceGuid}|ConvertTo-Json -Compress"
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',run],capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0,p.stderr.decode(errors='replace')[-1500:]
    import time
    api,k=_kernel();owner_file=CONTROL/'owner.json'
    for unused in range(100):
        if owner_file.exists():break
        time.sleep(.2)
    owner=read(owner_file);assert live(api,k,owner) is True
    receipt=dict(queued=True,persistent_task='TimeLearnerQueue-delay-native132-av26',prior_queue_owner_verified_absent=True,prior_queue_dispatched_workers=0,prior_queue_status='lost-before-first-worker-no-automatic-model-retry',controls=str(CONTROL),controls_commit=commit,owner=owner,kernel_live=True,expected_cpp_cases=132,Delay_cases=18,prior_cases=114,build_accepted=False,original_build_execution='descendants_remaining',current_science_not_changed=True,audit_and_native_are_production_workers=True,scientific_worker_admitted=False,initial_controls_bundle=file_record(CONTROL/'initial-controls.bundle'),controls_bundle_base64=base64.b64encode((CONTROL/'initial-controls.bundle').read_bytes()).decode(),scientific_verdict=None)
    (CONTROL/'dispatched.json').write_bytes(raw({k:v for k,v in receipt.items()if k!='controls_bundle_base64'}));print(json.dumps(receipt))

if __name__=='__main__':main()
