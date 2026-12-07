from pathlib import Path
import os,json,hashlib,subprocess,sys,unittest,importlib.util
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-frozen-physical-model-evaluation-win-a2';sys.path.insert(0,str(source));sha='28f748a17c9ff870790c263d563ad268c77219f1'
from Scripts.StructTrain.TimeLearner import validation
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.owned_python_job import _fixture_snapshot

def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
assert git(source,'rev-parse','HEAD')==sha
native=b/'jobs/windows-frozen-physical-model-evaluation-data7-a2';assert json.loads((native/'terminal.json').read_bytes())['native_checks_passed'];prior=json.loads((native/'native-gate/process/result.json').read_bytes());assert prior['all_processes_closed'] and prior['execution']=='completed' and prior['runtime_provenance']=='loaded_files_captured'
checks_spec=importlib.util.spec_from_file_location('closed_kernel_checks',source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py');checks=importlib.util.module_from_spec(checks_spec);checks_spec.loader.exec_module(checks);kernel=checks.verify_original_kernel(json.loads((native/'native-gate/process/owned-process.json').read_bytes()))
fixture=native/'native-gate/native';required=[fixture/('physical-data-frozen-'+top+suffix+'.json') for top in ('Classic','Branch') for suffix in ('-model-data','-source','-target','-foil')];assert all(f.is_file() for f in required)
name='windows-frozen-physical-data-python8-a2';controls=b/'controls/frozen-physical-data-python8-a2';output=b/'jobs'/name;assert not controls.exists() and not output.exists();controls.mkdir(parents=True);output.mkdir();(output/'tmp').mkdir();os.environ['TMPDIR']=str(output/'tmp')
closure=source_closure(source);assert closure==json.loads((native/'runtime.json').read_bytes())['source_closure']
module='Scripts.StructTrain.TimeLearner.tests.test_physical_model_data_evidence';ids=[t.id() for t in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==8 and not any('_FailedTest' in t for t in ids)
count,fp=validation.fixture_fingerprint(fixture,'**/*.json');declarations=dict(TIMELEARNER_PHYSICAL_DATA_DIR=dict(pattern='**/*.json',files=count,fingerprint=fp));bindings=dict(TIMELEARNER_PHYSICAL_DATA_DIR=str(fixture));suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures=declarations);validation.preflight(suite,bindings);write(controls/'suite.json',suite)
manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,executable=file_record(Path(sys.executable)),app_ini=file_record(controls/'suite.json'),compiler=file_record(Path(sys.executable)),build_flags=dict(role='actual_python_reader_validation_over_native_DATA_fixtures',compiler_field_role='python_interpreter_legacy_manifest_slot',app_ini_role='python_validation_suite_declaration',windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),resolved_libraries=[file_record(p) for p in sorted(Path(sys.executable).parent.glob('*.dll'))],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')});manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
write(controls/'runtime.json',manifest);write(controls/'native-prerequisite-kernel.json',kernel);(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n');(controls/'SCOPE.txt').write_text('Existing production validation CLI and Windows Job backend, actual8 Python DATA/scorer/CLI tests on7-case native outputs. Python interpreter manifest fields explicit, no new test runner or native algorithm copy. Original full247 failure remains; no scientific-worker admission. Source/fixture before-after byte verification and bounded child group; result must retain skips/failures.\n')
subprocess.run(['git','-C',str(controls),'init','-q'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
for k,v in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:subprocess.run(['git','-C',str(controls),'config',k,v],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
subprocess.run(['git','-C',str(controls),'add','-f','.'],check=True,creationflags=subprocess.CREATE_NO_WINDOW);subprocess.run(['git','-C',str(controls),'commit','-qm','Declare production Python8 over exact native frozen DATA fixtures'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
write(output/'controls.json',dict(path=str(controls),commit=git(controls,'rev-parse','HEAD')));write(output/'source-before.json',closure);before=_fixture_snapshot(suite,bindings,maximum_file_bytes=64*1024**2,maximum_total_bytes=128*1024**2);write(output/'fixtures-before.json',before)
passed=False
try:
 args=['-B','-m','Scripts.StructTrain.TimeLearner.validation',str(controls/'suite.json'),'--fixture','TIMELEARNER_PHYSICAL_DATA_DIR='+str(fixture),'--output',str(output/'validation')]
 result=execute(manifest,args,source,output/'process',memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=900,lock_file=b/'locks/worker.lock',cooperative_capture=False);write(output/'process-result.json',result)
 after=_fixture_snapshot(suite,bindings,maximum_file_bytes=64*1024**2,maximum_total_bytes=128*1024**2);write(output/'fixtures-after.json',after);assert before==after and source_closure(source)==closure;write(output/'source-after.json',source_closure(source));verify_runtime(manifest)
 record=json.loads((output/'validation/result.json').read_bytes());passed=result['execution']=='completed' and result['all_processes_closed'] and result['validity']=='valid' and result['runtime_provenance']=='loaded_files_captured' and record['assertion_status']=='passed' and record['executed_tests']==8 and not any(record[k] for k in ('failures','errors','skipped'));assert passed,(result,record)
finally:
 write(output/'terminal.json',dict(python_checks_passed=bool(passed),expected_tests=8,scientific_worker_admitted=False,scientific_verdict=None))
print(json.dumps(dict(job=name,python_checks_passed=bool(passed),controls=git(controls,'rev-parse','HEAD'),validation=record,process_execution=result['execution'],all_processes_closed=result['all_processes_closed'],runtime_provenance=result['runtime_provenance'],scientific_verdict=None)))
