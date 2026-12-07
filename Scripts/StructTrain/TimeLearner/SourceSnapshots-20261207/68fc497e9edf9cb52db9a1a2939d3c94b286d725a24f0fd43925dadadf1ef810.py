from pathlib import Path
import ctypes,datetime,hashlib,importlib.util,json,os,subprocess,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
api,k=_kernel()
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
    request=json.loads((c/'request.json').read_bytes());prior=b/'controls/heldout-cache-validated-archive-dn18'
    begun=time.monotonic();write(c/'waiting.json',dict(waiting_for=str(prior),maximum_wait_seconds=18000))
    while True:
        owner=prior/'owner.json';closed=owner.exists()and not live(api,k,json.loads(owner.read_bytes()))
        if closed and (prior/'exception.json').exists():raise RuntimeError('upstream_cache_archive_failed')
        processes=list(prior.rglob('owned-process.json'))
        closed=closed and processes and all(not live(api,k,json.loads(p.read_bytes()))for p in processes)
        if closed and (prior/'exception.json').exists():raise RuntimeError('upstream_cache_archive_failed')
        if closed and (prior/'terminal.json').exists():break
        assert time.monotonic()-begun<18000,'upstream_archive_not_closed_within_declared_wait'
        time.sleep(20)
    assert source_closure(sdk)['root']['head']==request['native_sdk_root']
    code=sdk/'Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp'
    assert file_record(code)['sha256']==request['native_cpp_sha256']
    cases,_=_literal_cases(code.read_bytes(),request['native_suites']+['NativeLearnedState','NativeRecognitionOwner','NativeRecognitionState'])
    declared=sorted({name for name in cases if name.split('/')[0]in request['native_suites']}|set(request['additional_tests']))
    assert set(request['additional_tests']).issubset(set(cases)) and len(declared)>=35
    write(c/'declared-inventory.json',dict(source=file_record(code),expected_test_ids=declared,
          declared_before_native_execution=True,scientific_training_result_inferred=False))
    git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    git('add','declared-inventory.json');git('commit','-qm','Declare current native dimension and lifecycle inventory before execution');git('bundle','create',str(c/'declared-controls.bundle'),'--all')
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(name,ctypes.c_ulonglong)for name in ('physical','available','pagefile','available_pagefile','virtual','available_virtual','extended')]
    memory=Memory();memory.length=ctypes.sizeof(memory)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    write(c/'capacity.json',dict(total_physical_bytes=memory.physical,available_physical_bytes=memory.available))
    assert memory.physical>=16*1024**3 and memory.available>=10*1024**3
    spec=json.loads((b/'controls/DATA3-sdk43-native-win-dh15/specification.json').read_bytes())
    spec.update(output_root=str(b/'jobs/native-dimension-lifecycle-closure-dn31'),expected_test_ids=declared,maximum_wall_seconds=3600)
    write(c/'specification.json',spec)
    driver=sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/validate-native.py'
    with (c/'driver.log').open('xb')as log:
        result=subprocess.run([sys.executable,'-B',str(driver),'--specification',str(c/'specification.json')],cwd=c,
                              stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=4800,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    out=b/'jobs/native-dimension-lifecycle-closure-dn31';terminal=json.loads((out/'terminal.json').read_bytes())
    assert result.returncode==0 and terminal['native_checks_passed'],'native_dimension_lifecycle_checks_failed'
    assert all(not live(api,k,json.loads(p.read_bytes()))for p in out.rglob('owned-process.json'))
    write(c/'terminal.json',dict(kind='timelearner_current_native_dimension_lifecycle_checks',schema_version=1,
          observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),native_cases=len(declared),
          gate=file_record(out/'gate-result.json'),declared_inventory=file_record(c/'declared-inventory.json'),
          native_sdk_root=request['native_sdk_root'],full_stage4_accepted=False,
          original_build_outcome_unchanged=True,scientific_training_result_inferred=False,scientific_verdict=None))
except BaseException as error:
    write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
