from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys,traceback
try:
    sys.dont_write_bytecode=True;b=Path('C:/Projects/TimeLearnerWorker')
    source=b/'source-physical-threshold-DATA3-sdk43-win-dg21';original=b/'jobs/windows-physical-threshold-DATA3-sdk43-build-dg21'
    audit=b/'jobs/windows-DATA3-sdk43-closed-build-audit-dh11';initial=b/'controls/physical-threshold-DATA3-sdk43-win-dg21'
    controls=b/'controls/DATA3-sdk43-native-win-dh15';attempt='windows-DATA3-sdk43-native-dh15';out=b/'jobs'/attempt
    root='891a75b39b2b020025aedc7e6158f89fd2f25ed2';profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
    def git(repo,*args,data=None):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],input=data,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    def raw(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
    def digest(p):
        with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
    assert not controls.exists()and not out.exists()and not(b/'requests'/attempt).exists()
    assert git(source,'rev-parse','HEAD').decode().strip()==root
    proof=json.loads((audit/'audit.json').read_bytes());terminal=json.loads((audit/'terminal.json').read_bytes())
    assert terminal['audit_passed']and terminal['original_build_outcome_unchanged']and proof['source_commit']==root
    assert proof['verified_source_files']==5180 and proof['original_execution']=='descendants_remaining'and not proof['original_build_accepted']
    assert not proof['compiled_tests_executed']and not proof['scientific_worker_admitted']
    spec0=json.loads((original/'specification.json').read_bytes());runtime=Path(spec0['runtime_root'])
    assert(runtime/'NeuroModelerConsole.ini').is_file()
    desc=importlib.util.spec_from_file_location('closed_build_checks',profile/'audit-closed-build.py');checks=importlib.util.module_from_spec(desc);desc.loader.exec_module(checks)
    kernel=checks.verify_original_kernel(json.loads((original/'build-process/owned-process.json').read_bytes()))
    sys.path.insert(0,str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
    assert source_closure(source)==proof['source_closure']
    cohort=json.loads((initial/'cohort.json').read_bytes());ids=cohort['expected_test_ids'];assert len(ids)==len(set(ids))==43
    selected=[]
    for name,suites in [('Test_PulseLib_PhysicalModelData.cpp',['NativePhysicalModelData','NativePhysicalDataConversion','NativePhysicalThresholdCandidate','NativePhysicalDynamicsContinuity']),('Test_PulseLib_NativeModelEditor.cpp',['NativeThresholdContract','NativeThresholdCandidate','NativeCalibrationPrecondition','NativeDiagnosticThreshold'])]:
        found,_=_literal_cases((source/'Tests/Integration/Libraries'/name).read_bytes(),suites);selected.extend(x for x in found if x.split('/')[0]in suites)
    assert set(selected)==set(ids)and len(selected)==43
    spec=dict(kind='timelearner_windows_native_validation',schema_version=1,source_root=str(source),source_commit=root,runtime_root=str(runtime),closed_build_audit=str(audit),output_root=str(out),cmake_cache=str(Path(spec0['build_root'])/'CMakeCache.txt'),worker_sha256=digest(profile/'validate-native.py'),audit_records={p.name:digest(p)for p in audit.iterdir()if p.is_file()},expected_test_ids=ids,maximum_wall_seconds=7200,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32))
    controls.mkdir();git(controls,'init','-q');git(controls,'config','user.name','TimeLearner worker');git(controls,'config','user.email','timelearner@local')
    (controls/'.gitattributes').write_bytes(b'* -text\n');(controls/'specification.json').write_bytes(raw(spec));(controls/'cohort.json').write_bytes(raw(cohort));(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
    git(controls,'add','.');git(controls,'commit','-qm','Verify exact43 physical DATA3 and threshold cases on audited Windows SDK artifacts')
    blob=git(source,'hash-object','-w','--stdin',data=raw(spec)).decode().strip();assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
    command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(profile/'launch-sdk-build.ps1'),'-ToolRoot',str(source),'-ToolCommit',root,'-SpecificationBlob',blob,'-Attempt',attempt,'-WorkerName','validate-native.py']
    result=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
    assert result.returncode==0,result.stderr.decode('utf-8',errors='replace')[-1200:]
    print(json.dumps(dict(dispatched=True,attempt=attempt,controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),specification_blob=blob,dispatch=json.loads(result.stdout.decode('utf-8-sig')),source_commit=root,PulseLib=proof['source_closure']['Libraries/Nmsdk-PulseLib']['head'],expected_cpp_tests=43,same_selection_as_M40=True,kernel=kernel,original_build_accepted=False,scientific_worker_admitted=False,scientific_verdict=None)))
except BaseException as e:
    print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)));raise
