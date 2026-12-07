from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback,unittest
try:
    base=Path('C:/Projects/TimeLearnerWorker');actor=base/'source-two-sweep-primary-audit-win-ad3'
    head='3d23acecf1308207c9f715be561a13bc2678a619'
    def git(*args,cwd=actor):
        return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,
            stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
    sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.validation import package_fingerprint
    native_job=base/'jobs/windows-branch-count-two-sweeps-g2';prior=base/'controls/windows-branch-count-two-sweeps-g2'
    declared=json.loads((prior/'specification.json').read_bytes())
    original=Path(declared['original_job']['path']);assert file_record(original)==declared['original_job']
    from Scripts.StructTrain.TimeLearner.prepared_count_training import doubled_sweep_count_job
    expected=doubled_sweep_count_job(json.loads(original.read_bytes()),declared['run_id'])
    actual_job=Path(declared['job_file']['path']);assert file_record(actual_job)==declared['job_file']
    assert json.loads(actual_job.read_bytes())==expected,'original_two_sweep_declaration_or_budget_changed'
    owner=native_job/'train/process/owned-process.json';saved=json.loads(owner.read_bytes());assert saved['pid']==21328 and saved['creation_filetime']=='134398728342403660'
    name='windows-two-sweep-primary-audit-ad4';controls=base/'controls'/name;output=base/'jobs'/name
    assert not controls.exists() and not output.exists();controls.mkdir();output.mkdir()
    module='Scripts.StructTrain.TimeLearner.tests.test_closed_doubled_count_training'
    def tests(suite):
        for test in suite:
            if isinstance(test,unittest.TestSuite):yield from tests(test)
            else:yield test.id()
    ids=sorted(tests(unittest.defaultTestLoader.loadTestsFromName(module)));assert len(ids)==1
    worker=r'''from pathlib import Path
import json,os,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.validation import run_suite,fixture_fingerprint
from Scripts.StructTrain.TimeLearner.native_evidence import require
output=Path(d['output']);temporary=output/'tmp';temporary.mkdir();os.environ['TMPDIR']=str(temporary)
bindings=dict(TIMELEARNER_MATCHED_COUNT_NATIVE=str(Path(d['source_job'])/'train/native'),TIMELEARNER_MATCHED_COUNT_ORIGINAL=str(c/'original-fixture'))
suite=json.loads((c/'suite.json').read_bytes())
before={k:fixture_fingerprint(Path(v),suite['fixtures'][k]['pattern']) for k,v in bindings.items()}
result=run_suite(suite,bindings,output/'validation')
require({k:fixture_fingerprint(Path(v),suite['fixtures'][k]['pattern']) for k,v in bindings.items()}==before,'closed_count_primary_changed_after_audit')
raise SystemExit(0 if result['assertion_status']=='passed' else 1)
'''
    supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.validation import fixture_fingerprint
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(name,value):(c/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def task():
 ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-branch-count-two-sweeps-g2');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,check=True)
 return json.loads(r.stdout.decode('utf-8-sig'))
handle=None;api=_Windows();k=C.WinDLL('kernel32',use_last_error=True)
k.GetCurrentProcess.restype=C.c_void_p;k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p;k.CloseHandle.argtypes=[C.c_void_p]
try:
 write('queue-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256'] and file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']
 owner=Path(d['source_owner']['path']);assert file_record(owner)==d['source_owner']
 saved=json.loads(owner.read_bytes());closed_record=Path(d['source_job'])/'train/process/result.json'
 recorded_closed=closed_record.exists() and json.loads(closed_record.read_bytes()).get('all_processes_closed') is True
 handle=None if recorded_closed else k.OpenProcess(0x101000,False,saved['pid'])
 if handle:
  actual=api.identity(handle);assert actual['creation_filetime']==saved['creation_filetime'] and os.path.samefile(actual['executable'],saved['executable'])
 source=Path(d['source_job']);start=time.monotonic()
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('closed_count_audit_queue_cancelled_without_stopping_Train')
  if time.monotonic()-start>d['maximum_wait_seconds']:raise TimeoutError('closed_count_audit_source_still_not_ready')
  running=bool(handle and api.running(handle));reason='waiting_for_exact_native_Train'
  if not running:
   snapshot=task()
   if snapshot['state']==3 and snapshot['instances']==0:
    if snapshot['last_result']!=0 or (source/'exception.json').exists():raise RuntimeError('original_count_controller_finished_with_error')
    terminal=source/'terminal.json';process=source/'train/process/result.json'
    if terminal.exists() and process.exists():
     t=json.loads(terminal.read_bytes());p=json.loads(process.read_bytes())
     assert t['execution']=='completed' and p['execution']=='completed' and p['all_processes_closed'] and p['runtime_provenance']=='loaded_files_captured'
     memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
     if memory.available_physical>=d['memory_bytes']+256*1024**2:
      write('source-closure.json',dict(observed_utc=datetime.now(timezone.utc).isoformat(),task=snapshot,process_record=file_record(process),pending_terminal=file_record(terminal),native_owner_record=file_record(owner),all_source_groups_closed=True,available_physical_bytes=int(memory.available_physical)));break
     reason='waiting_for_memory_headroom_after_closed_Train'
   else:reason='waiting_for_original_controller_task_closure'
  write('queue-state.json',dict(reason=reason,source_native_running=running,elapsed_wait_seconds=time.monotonic()-start,observed_utc=datetime.now(timezone.utc).isoformat(),no_Train_restarted=True,scientific_verdict=None))
  time.sleep(10)
 if handle:k.CloseHandle(handle);handle=None
 original=Path(d['original_job']['path']);assert file_record(original)==d['original_job'];fixture=c/'original-fixture';fixture.mkdir();(fixture/'job.json').write_bytes(original.read_bytes())
 declarations={}
 for name,root in [('TIMELEARNER_MATCHED_COUNT_NATIVE',source/'train/native'),('TIMELEARNER_MATCHED_COUNT_ORIGINAL',fixture)]:
  pattern='**/*.*'
  actual={p for p in root.rglob('*') if p.is_file()};matched=set(root.glob(pattern))
  assert actual and matched==actual and all(p.is_file() and not p.is_symlink() and not p.is_junction() for p in matched),'closed_count_fixture_does_not_cover_every_actual_file'
  count,fingerprint=fixture_fingerprint(root,pattern);declarations[name]=dict(pattern=pattern,files=count,fingerprint=fingerprint)
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=d['name'],package_fingerprint=d['package_fingerprint'],modules=[d['module']],expected_test_ids=d['expected_test_ids'],fixtures=declarations)
 write('suite.json',suite)
 runtime=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py')
 runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Full primary audit after exact N0 Train/controller closure; no new model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write('runtime.json',runtime)
 write('queue-state.json',dict(reason='running_full_primary_audit',source_groups_closed=True,scientific_verdict=None))
 with _environment({key:runtime['loader_environment'].get(key) for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=d['memory_bytes'],maximum_processes=16,maximum_wall_seconds=d['maximum_audit_seconds'],lock_file=Path(d['base'])/'locks/worker.lock',cooperative_capture=False)
 write('process-result.json',result)
 validation=json.loads((Path(d['output'])/'validation/result.json').read_bytes())
 assert result['execution']=='completed' and result['all_processes_closed'] and validation['assertion_status']=='passed'
 proof=json.loads((Path(d['output'])/'tmp/two-sweep-count-training-audit.json').read_bytes())
 write('source-audit.json',proof['full_primary_audit']['training_audit'])
 write('terminal.json',dict(execution='completed',validity='valid',full_primary_audit_complete=True,validation=validation,actual_training_outcome=proof['full_primary_audit']['training_outcome'],completed_boundary=proof['full_primary_audit']['completed_boundary'],next_operation=proof['next_operation'],source_package_full_decodes=proof['source_package_full_decodes'],source_root=d['source_root'],new_model_executed=False,classification_performed=False,scientific_verdict=None))
except BaseException as error:
 write('exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if handle:k.CloseHandle(handle)
'''
    (controls/'worker.py').write_text(worker,encoding='utf-8',newline='\n')
    (controls/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
    declaration=dict(name=name,base=str(base),actor=str(actor),source_root=head,output=str(output),source_job=str(native_job),
        source_owner=file_record(owner),original_job=file_record(original),native_runtime=str(prior/'runtime.json'),
        worker_sha256=hashlib.sha256((controls/'worker.py').read_bytes()).hexdigest(),supervisor_sha256=hashlib.sha256((controls/'supervisor.py').read_bytes()).hexdigest(),
        module=module,expected_test_ids=ids,package_fingerprint=package_fingerprint(),
        maximum_wait_seconds=72000,maximum_audit_seconds=7200,memory_bytes=16*1024**3,
        source_Native_and_controller_must_close=True,scientific_verdict=None)
    (controls/'specification.json').write_text(json.dumps(declaration,indent=2)+'\n')
    (controls/'.gitattributes').write_text('* -text\n')
    line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(controls/'supervisor.py'),str(controls)])
    (controls/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(controls/'stdout.log')+'" 2>"'+str(controls/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
    git('init','-q',cwd=controls);git('config','user.name','TimeLearner Agent',cwd=controls);git('config','user.email','timelearner@local',cwd=controls)
    git('add','-f','.',cwd=controls);git('commit','-qm','Queue complete N0 primary audit only after exact original owner closure',cwd=controls)
    commit=git('rev-parse','HEAD',cwd=controls)
    old=base/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1';text=old.read_text(encoding='utf-8-sig')
    assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT24H')
    (controls/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
    assert result.returncode==0,'scheduled_audit_queue_dispatch_failed'
    task=json.loads(result.stdout.decode('utf-8-sig'));(controls/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
    print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,task=task,source_root=head,
        source_training_job=str(native_job),expected_original_native_pid=saved['pid'],waiting_before_memory_reservation=True,
        memory_bytes=16*1024**3,maximum_wait_seconds=72000,maximum_audit_seconds=7200,
        original_Train_not_restarted=True,scientific_verdict=None)))
except BaseException as error:print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
