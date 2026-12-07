from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback,xml.etree.ElementTree as ET
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());actor=Path(d['actor']);out=Path(d['output']);source=Path(d['source']);framework=Path(d['framework'])
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def inventory():
 paths=[p for p in framework.rglob('*') if p.is_file() and '.git'not in p.relative_to(framework).parts]
 return {str(p):file_record(p) for p in [c/'CMakeLists.txt',*[source/p for p in d['selected']],*paths]}
def runtime(executable,phase):
 r=dict(schema_version=2,source_closure=dict(kind='actual_Console_capture_regression',tool_root=d['source_root'],input_inventory_sha256=digest_json(before)),
  executable=file_record(executable),app_ini=file_record(c/'specification.json'),compiler=file_record(Path('/usr/bin/g++').resolve()),
  resolved_libraries=resolved_libraries(executable),loaded_process_files=None,loader_environment={},build_flags=dict(role=phase))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);return r
try:
 write(out/'owner.json',_identity(os.getpid()));before=inventory();write(out/'source-inventory.json',before)
 build=out/'cmake-build';records={}
 phases=[('configure',Path('/usr/bin/cmake'),['-S',str(c),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release'],False),
  ('build',Path('/usr/bin/cmake'),['--build',str(build),'--target','Test_TimeLearner_RuntimeCapture','--parallel','2'],False),
  ('test',build/'runtime/Test_TimeLearner_RuntimeCapture',['--gtest_filter=NativeRuntimeCapture.*','--gtest_output=xml:'+str(out/'junit.xml')],True)]
 for phase,exe,args,capture in phases:
  r=runtime(exe,phase);write(out/(phase+'-runtime.json'),r)
  result=execute(r,args,c,out/phase,600,memory_bytes=2*1024**3,tasks=128,cooperative_capture=capture)
  records[phase]=result;write(out/(phase+'-result.json'),result)
  assert result['execution']=='completed' and result['all_processes_closed'],phase+'_failed'
  assert inventory()==before,'source_changed_during_regression'
 tests=ET.parse(out/'junit.xml').findall('.//testcase');expected={'AcceptsSameProcessAfterFormerTenSecondDeadline','RejectsAcknowledgementForAnotherProcess','MissingAcknowledgementRemainsBoundedAndNegative'}
 assert len(tests)==3 and {t.get('name') for t in tests}==expected and all(not list(t) for t in tests)
 assert records['test']['runtime_provenance']=='loaded_files_captured'
 write(out/'terminal.json',dict(execution='completed',validity='valid',expected=3,passed=3,failures=0,source_root=d['source_root'],source_files_unchanged=True,
  actual_production_header_and_CMake_target_used=True,full_SDK_rebuilt=False,scientific_model_executed=False,processes=records,JUnit=file_record(out/'junit.xml'),scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
