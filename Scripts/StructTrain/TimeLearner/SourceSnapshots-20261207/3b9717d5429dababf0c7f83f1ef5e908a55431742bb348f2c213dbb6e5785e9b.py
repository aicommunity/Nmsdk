from pathlib import Path
import hashlib,json,os,subprocess,sys,tarfile,traceback,unittest
try:
    base=Path('C:/Projects/TimeLearnerWorker');actor=base/'source-frozen-iti-design-win-a1'
    head='b917c514130981fac95b73562fbc427bd649cc79'
    def git(*args,cwd=actor):
        return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],
            cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    assert git('rev-parse','HEAD')==head
    assert not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all')
    sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner.native_evidence import load
    from Scripts.StructTrain.TimeLearner.validation import package_fingerprint,fixture_fingerprint
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    import ctypes as C
    api=_Windows();memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
    assert memory.available_physical>=6*1024**3 and os.cpu_count()>=4,'insufficient_short_validation_headroom'
    name='windows-frozen-iti-design-validation-a2';controls=base/'controls'/name;output=base/'jobs'/name
    fixture=base/'fixtures/frozen-iti-design-a2'
    assert not controls.exists() and not output.exists() and not fixture.exists()
    original=base/'jobs/windows-recognition-physical-replay-a1'
    closed=load(original/'terminal.json')
    assert closed['execution']=='completed' and closed['validity']=='valid'
    assert closed['all_eight_waveforms_and_events_preserved'] is True and closed['transfer_valid'] is True
    assert load(original/'process-result.json')['all_processes_closed'] is True
    files={'job.json':base/'jobs/windows-recognition-physical-replay-a1-inputs/job.json',
           'runtime.json':base/'controls/windows-recognition-physical-replay-a1/runtime.json'}
    fixture.mkdir(parents=True);controls.mkdir();output.mkdir()
    records={}
    for filename,path in files.items():
        raw=path.read_bytes();assert 0<len(raw)<16*1024**2
        (fixture/filename).write_bytes(raw)
        records[filename]=dict(source_path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        assert hashlib.sha256(path.read_bytes()).hexdigest()==records[filename]['sha256']
    job=load(fixture/'job.json')
    assert job['kind']=='timelearner_native_physical_model_evaluation_job' and len(job['trials'])==8
    recorded=load(base/'controls/windows-recognition-physical-replay-a1/specification.json')
    assert job['source_model_data']['model_revision']==closed['model_revision']==recorded['source_model_revision']
    assert records['job.json']['sha256']==recorded['input_inventory']['job.json']['sha256']

    reference=dict(kind='actual_closed_Windows_DATA_fixture',source_terminal=str(original/'terminal.json'),
                   source_terminal_sha256=hashlib.sha256((original/'terminal.json').read_bytes()).hexdigest(),
                   files=records,shared_archive_not_required_for_this_existing_local_fixture=True)
    (fixture/'provenance.json').write_text(json.dumps(reference,indent=2)+'\n')
    module='Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_iti_design'
    def tests(suite):
        for item in suite:
            if isinstance(item,unittest.TestSuite):yield from tests(item)
            else:yield item.id()
    ids=sorted(tests(unittest.defaultTestLoader.loadTestsFromName(module)));assert len(ids)==5
    count,fingerprint=fixture_fingerprint(fixture,'*.json');assert count==3
    suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,
        package_fingerprint=package_fingerprint(),modules=[module],expected_test_ids=ids,
        fixtures=dict(TIMELEARNER_ITI_SOURCE=dict(pattern='*.json',files=count,fingerprint=fingerprint)))
    (controls/'suite.json').write_text(json.dumps(suite,indent=2)+'\n')
    worker=r'''from pathlib import Path
import ctypes as C,json,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
k=C.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];k.SetPriorityClass.restype=C.c_int
if not k.SetPriorityClass(k.GetCurrentProcess(),0x4000):raise C.WinError(C.get_last_error())
from Scripts.StructTrain.TimeLearner.validation import run_suite
r=run_suite(json.loads((c/'suite.json').read_bytes()),dict(TIMELEARNER_ITI_SOURCE=d['fixture']),Path(d['output'])/'validation')
raise SystemExit(0 if r['assertion_status']=='passed' else 1)
'''
    supervisor=r'''from pathlib import Path
import hashlib,json,os,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
try:
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256']
 runtime=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py')
 runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Low priority Python condition checks against real DATA; no native model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
 with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'validation.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n')
 record=json.loads((Path(d['output'])/'validation/result.json').read_bytes())
 terminal=dict(passed=result['execution']=='completed' and result['all_processes_closed'] and record['assertion_status']=='passed',process=result,validation=record,source_root=d['source_root'],native_model_executed=False,concurrent_training_not_restarted=True,scientific_verdict=None)
 (c/'terminal.json').write_text(json.dumps(terminal,indent=2)+'\n')
 if not terminal['passed']:raise RuntimeError('iti_design_validation_failed')
except BaseException as error:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
'''
    (controls/'worker.py').write_text(worker,encoding='utf-8',newline='\n')
    (controls/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
    declaration=dict(actor=str(actor),source_root=head,name=name,output=str(output),fixture=str(fixture),
        native_runtime=str(base/'controls/windows-prepared-long-model-threshold-a2/runtime.json'),
        worker_sha256=hashlib.sha256((controls/'worker.py').read_bytes()).hexdigest(),
        fixture_archive=reference,available_physical_bytes_at_admission=int(memory.available_physical),
        python_memory_bytes=2*1024**3,maximum_wall_seconds=900,worker_priority='below_normal',
        simultaneous_native_Train_runtime_unchanged=True,scientific_verdict=None)
    (controls/'specification.json').write_text(json.dumps(declaration,indent=2)+'\n')
    (controls/'.gitattributes').write_text('* -text\n')
    line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(controls/'supervisor.py'),str(controls)])
    (controls/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(controls/'stdout.log')+'" 2>"'+str(controls/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
    git('init','-q',cwd=controls);git('config','user.name','TimeLearner Agent',cwd=controls);git('config','user.email','timelearner@local',cwd=controls)
    git('add','-f','.',cwd=controls);git('commit','-qm','Declare low priority actual-DATA cadence/reset condition checks',cwd=controls)
    commit=git('rev-parse','HEAD',cwd=controls)
    old=base/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1'
    text=old.read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text
    text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT30M')
    (controls/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
    assert result.returncode==0,'scheduled_task_dispatch_failed'
    task=json.loads(result.stdout.decode('utf-8-sig'));(controls/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
    print(json.dumps(dict(started=True,name=name,controls_commit=commit,task=task,source_root=head,expected_tests=5,
        output=str(output),memory_bytes=2*1024**3,maximum_wall_seconds=900,worker_priority='below_normal',
        admission_available_physical_bytes=int(memory.available_physical),fixture_archive=reference,
        no_model_started_or_restarted=True,scientific_verdict=None)))
except BaseException as error:
    print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
