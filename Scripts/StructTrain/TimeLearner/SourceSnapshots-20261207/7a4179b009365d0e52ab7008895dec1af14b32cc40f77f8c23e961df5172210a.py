from pathlib import Path
import json,sys,subprocess,hashlib,os
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-timing-neighbourhood-win-a2';sha='93894ddfac0b0cf25fb5e87c4e2de3813d17587a';sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
def git(repo,*args,data=None):return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(repo),*args],input=data,stderr=subprocess.PIPE,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def raw(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
assert git(source,'rev-parse','HEAD').decode().strip()==sha
closed=b/'jobs/windows-timing-neighbourhood-native218-a1';assert json.loads((closed/'terminal.json').read_bytes())['native_checks_passed'] is True
native=json.loads((closed/'native-gate/process/result.json').read_bytes());assert native['all_processes_closed'] is True and native['execution']=='completed'
old=b/'controls/timing-neighbourhood-native218-win-a1';spec=json.loads(git(old,'show','HEAD:specification.json'))
ids=['NativeBurstAssignment/'+name for name in ('Classic2000','Branch2000','Classic20000','Branch20000','ClassicFour2000','BranchFour2000','ClassicSix2000','BranchSix2000')]
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
path='Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp';code=git(source,'show','HEAD:'+path);recognized,_=_literal_cases(code,['NativeBurstAssignment']);assert set(ids)<=set(recognized)
assert (source/path).read_bytes()==code
name='windows-timing-neighbourhood-native-burst8-a1';controls=b/'controls/timing-neighbourhood-native-burst8-a1';assert not controls.exists() and not (b/'jobs'/name).exists()
spec.update(output_root=str(b/'jobs'/name),expected_test_ids=ids);assert spec['process_limits']==dict(memory_bytes=3*1024**3,maximum_processes=32) and spec['maximum_wall_seconds']==3600
controls.mkdir();git(controls,'init','-q')
for k,v in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',k,v)
(controls/'.gitattributes').write_bytes(b'* -text\n');data=raw(spec);(controls/'specification.json').write_bytes(data)
(controls/'cohort.json').write_bytes(raw(dict(kind='timelearner_windows_actual_native_burst_control',schema_version=1,source=path,source_sha256=hashlib.sha256(code).hexdigest(),expected_test_ids=ids,count=len(ids),scope='Real Classic/Branch scheduler/burst/assigned-peak fixtures at2000/20000Hz plus N4/N6; no new cold Train/classification or full Windows scientific admission.')))
(controls/'prepare.py').write_bytes(Path(__file__).read_bytes());git(controls,'add','-f','.');git(controls,'commit','-qm','Declare actual Classic Branch native burst and dimension controls on current Windows SDK')
blob=git(source,'hash-object','-w','--stdin',data=data).decode().strip();assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
prepared=dict(prepared=True,started=False,attempt=name,source=str(source),source_commit=sha,specification_blob=blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),launch_script=str(source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1'),worker_name='validate-native.py',expected_cpp_tests=8,scientific_worker_admitted=False)
(b/'git-transfers/timing-neighbourhood-win-a2/prepared-native-burst8.json').write_bytes(raw(prepared));print(json.dumps(prepared))
