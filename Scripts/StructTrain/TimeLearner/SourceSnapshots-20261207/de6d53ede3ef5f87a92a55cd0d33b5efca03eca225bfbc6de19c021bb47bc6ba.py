from pathlib import Path,PurePosixPath
import hashlib,json,os,subprocess,sys,tarfile,traceback,unittest,base64,io
try:
    base=Path('C:/Projects/TimeLearnerWorker');actor=base/'source-audited-response-timing-win-ar3'
    head='3edf1397a44ac2bed9c65191cd43ba39b93cdc24'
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
    name='windows-audited-response-timing-validation-ar14';controls=base/'controls'/name;output=base/'jobs'/name
    fixture=base/'fixtures/recorded-eight-report-guards-ar14'
    assert not controls.exists() and not output.exists() and not fixture.exists()
    fixture.mkdir(parents=True);controls.mkdir();output.mkdir()
    payload={'archive': {'kind': 'nmsdk_structtrain_external_object', 'schema_version': 1, 'archive_root': '/media/user/Data/Nmsdk-StructTrainExpArchive', 'object': 'objects/sha256/31/31e791bdbe3a6eb628c16b06806cb63a45a9b6f8fe7f7bbab2edebcf91cf4b6d', 'sha256': '31e791bdbe3a6eb628c16b06806cb63a45a9b6f8fe7f7bbab2edebcf91cf4b6d', 'bytes': 455524}, 'members': {'original-audit.json': {'bytes': 209862, 'sha256': 'ded244c88f8f4c7aeb862f080a7c3253f278d5d129b3f6fd5ff5e20b51bd5171'}, 'native/execution.json': {'bytes': 3109, 'sha256': '81a516543d6827a68d41c46c3b6039cbdfb420ffa95b69a082aea1b37dac8f38'}, 'native/evaluation.json': {'bytes': 4127, 'sha256': '7b68764d9be5ddc0155d382c0157d9568102d49989557ed6678224314d2e083a'}, 'native/trial-0.json': {'bytes': 1816825, 'sha256': '0a923f2c73b7b99182347829cd52fcac2e9967d6d5d47c31a92faa8e73771ba0'}, 'native/trial-1.json': {'bytes': 1748957, 'sha256': '7f7275f1ca2b0d204cb7b9d773a71a4add512fa8ecc54a16f990f20664405088'}, 'native/trial-2.json': {'bytes': 1749001, 'sha256': 'f050826f76d32e14be84c7d6f79f1f9585a06699c75c295206754b986da5e523'}, 'native/trial-3.json': {'bytes': 1748496, 'sha256': '7479c145fb6c64a2ecae9a4f459953567152cdcd132c735434994362a9a61087'}, 'native/trial-4.json': {'bytes': 1749185, 'sha256': 'ea94309b7a4c7c7bdd8bb0319ac9c9774c3ad51fa02d653392bf4dff5afa588b'}, 'native/trial-5.json': {'bytes': 1753276, 'sha256': '38f42d8673a30e56a56b8e244288ca7ad2c78937a4d72e75ae1c7f370f1eb13c'}, 'native/trial-6.json': {'bytes': 1825040, 'sha256': '7ff4a1f41582442801978b2a7a96797f1e93ee0b7256e5c0906530fa1c4745ca'}, 'native/trial-7.json': {'bytes': 1754065, 'sha256': '29405027bacbf1e85ef613089b8bc56a6b89f6c353621313eb278309c16eb5b6'}, 'fixture-provenance.json': {'bytes': 1095, 'sha256': 'abf71cef630bbf627efd4879786c75b07da124c0add8c10c3d1dae819fe6de06'}}, 'metadata': {'kind': 'timelearner_actual_prepared_report_rule_fixture', 'schema_version': 1, 'source_audit': '/home/user/timelearner-refactor/requests/classic-measured-count-recognition-elder-s1/threshold/independent-audit.json', 'source_native': '/home/user/timelearner-refactor/readbacks/classic-measured-count-recognition-elder-s1-threshold/native', 'source_audit_sha256': 'ded244c88f8f4c7aeb862f080a7c3253f278d5d129b3f6fd5ff5e20b51bd5171', 'source_execution_sha256': '0007b04b59e51bfaa069bc3ff33db7039c1e3118aa44a5664dcd6561442b9a0b', 'source_model_revision': 'dda7e4f787a4654d4b5b4f7d74e9d45d771aa0047f3a101fa403c77c0d06cf3b', 'counts': {'TP': 1, 'FP': 1, 'FN': 0, 'TN': 6, 'targets': 1, 'foils': 7, 'target_trials_with_outside_spikes': 0, 'accuracy': 0.875, 'target_hit_rate': 1.0, 'foil_response_rate': 0.14285714285714285}, 'source_recorded_by_prior_full_audit': True, 'new_full_model_reaudit_performed': False, 'derived_binding_is_rule_test_fixture_only': True, 'new_native_model_executed': False, 'scientific_verdict': None}}
    item=dict(payload['archive'],members=payload['members'])
    cache=base/'downloads/report-rule-ar11-cache/fixture.tar.xz'
    raw=cache.read_bytes()
    assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
    seen=set()
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz')as tar:
        for member in tar:
            relative_name=member.name;relative=PurePosixPath(relative_name)
            assert member.isfile() and not relative.is_absolute() and all(t not in ('','.','..')for t in relative_name.split('/')) and relative_name not in seen and relative_name in item['members']
            seen.add(relative_name);p=fixture/Path(*relative.parts);assert p.resolve().is_relative_to(fixture.resolve());p.parent.mkdir(parents=True,exist_ok=True)
            body=tar.extractfile(member).read();assert len(body)==item['members'][relative_name]['bytes'] and hashlib.sha256(body).hexdigest()==item['members'][relative_name]['sha256'];p.write_bytes(body)
    assert seen==set(item['members'])
    reference=dict(payload['metadata'],archive=payload['archive'],members=len(seen),all_member_sha256_verified=True)
    modules=['Scripts.StructTrain.TimeLearner.tests.test_prepared_report_inputs']
    def tests(suite):
        for item in suite:
            if isinstance(item,unittest.TestSuite):yield from tests(item)
            else:yield item.id()
    ids=sorted(i for module in modules for i in tests(unittest.defaultTestLoader.loadTestsFromName(module)));assert len(ids)==11
    count,fingerprint=fixture_fingerprint(fixture,'**/*.json');assert count==12
    suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,
        package_fingerprint=package_fingerprint(),modules=modules,expected_test_ids=ids,
        fixtures={key:dict(pattern='**/*.json',files=count,fingerprint=fingerprint)for key in ('TIMELEARNER_BOUND_REPORT_CORPUS',)})
    (controls/'suite.json').write_text(json.dumps(suite,indent=2)+'\n')
    worker=r'''from pathlib import Path
import ctypes as C,json,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
k=C.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];k.SetPriorityClass.restype=C.c_int
if not k.SetPriorityClass(k.GetCurrentProcess(),0x4000):raise C.WinError(C.get_last_error())
from Scripts.StructTrain.TimeLearner.validation import run_suite
r=run_suite(json.loads((c/'suite.json').read_bytes()),{key:d['fixture']for key in ('TIMELEARNER_BOUND_REPORT_CORPUS',)},Path(d['output'])/'validation')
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
 runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Low priority report byte-binding and event-timing checks on actual recorded data; no model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
 with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'validation.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n')
 record=json.loads((Path(d['output'])/'validation/result.json').read_bytes())
 terminal=dict(passed=result['execution']=='completed' and result['all_processes_closed'] and record['assertion_status']=='passed',process=result,validation=record,source_root=d['source_root'],native_model_executed=False,concurrent_training_not_restarted=True,scientific_verdict=None)
 (c/'terminal.json').write_text(json.dumps(terminal,indent=2)+'\n')
 if not terminal['passed']:raise RuntimeError('report_input_and_timing_validation_failed')
except BaseException as error:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
'''
    (controls/'worker.py').write_text(worker,encoding='utf-8',newline='\n')
    (controls/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
    declaration=dict(actor=str(actor),source_root=head,name=name,output=str(output),fixture=str(fixture),
        native_runtime=str(base/'controls/windows-measured-count-recognition-physical-replay-q1/runtime.json'),
        worker_sha256=hashlib.sha256((controls/'worker.py').read_bytes()).hexdigest(),
        fixture_archive=reference,available_physical_bytes_at_admission=int(memory.available_physical),
        python_memory_bytes=2*1024**3,maximum_wall_seconds=900,worker_priority='below_normal',
        simultaneous_native_Train_runtime_unchanged=True,scientific_verdict=None)
    (controls/'specification.json').write_text(json.dumps(declaration,indent=2)+'\n')
    (controls/'.gitattributes').write_text('* -text\n')
    line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(controls/'supervisor.py'),str(controls)])
    (controls/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(controls/'stdout.log')+'" 2>"'+str(controls/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
    git('init','-q',cwd=controls);git('config','user.name','TimeLearner Agent',cwd=controls);git('config','user.email','timelearner@local',cwd=controls)
    git('add','-f','.',cwd=controls);git('commit','-qm','Validate report byte binding and separate event timing using actual eight recorded responses',cwd=controls)
    commit=git('rev-parse','HEAD',cwd=controls)
    old=base/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1'
    text=old.read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text
    text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT30M')
    (controls/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
    assert result.returncode==0,'scheduled_task_dispatch_failed'
    task=json.loads(result.stdout.decode('utf-8-sig'));(controls/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
    print(json.dumps(dict(started=True,name=name,controls_commit=commit,task=task,source_root=head,expected_tests=11,
        output=str(output),memory_bytes=2*1024**3,maximum_wall_seconds=900,worker_priority='below_normal',
        admission_available_physical_bytes=int(memory.available_physical),fixture_archive=reference,
        no_model_started_or_restarted=True,scientific_verdict=None)))
except BaseException as error:
    print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
