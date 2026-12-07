from pathlib import Path
import os,json,hashlib,subprocess,sys,unittest,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-json-transport-a1';sdk=b/'source-terminal-physical-data8-win-a5';sys.path.insert(0,str(source));sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1';name='windows-json-carrier-a1';controls=b/'controls'/name;output=b/'jobs'/name;native=b/'jobs/windows-offline-n4-branch-on-a2/science-train/native';output.mkdir(exist_ok=False);(output/'tmp').mkdir();os.environ['TMPDIR']=str(output/'tmp');os.environ['TEMP']=str(output/'tmp');os.environ['TMP']=str(output/'tmp')
from Scripts.StructTrain.TimeLearner import validation
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.owned_python_job import _fixture_snapshot

def git(repo,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
try:
 assert git(source,'rev-parse','HEAD')=='80059519dc15b9bd23c22456bf166a3903d7cec7' and not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 execution=json.loads((native/'execution.json').read_bytes());assert execution['training_outcome']=='budget_exhausted' and execution['execution']=='completed';original=json.loads((native.parent/'process-result.json').read_bytes());assert original['all_processes_closed'] and original['execution']=='completed'
 closure=source_closure(sdk);assert closure['root']['head']=='bd9ea23aedd3520c2695fc6cb1d083921053f888'
 modules=['Scripts.StructTrain.TimeLearner.tests.test_json_transport','Scripts.StructTrain.TimeLearner.tests.test_json_transport_actual'];ids=[t.id() for module in modules for t in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==5 and not any('_FailedTest' in t for t in ids)
 declarations={};bindings={}
 for key,pattern in [('TIMELEARNER_JSON_TRANSPORT_NATIVE_JSON','*.json'),('TIMELEARNER_JSON_TRANSPORT_NATIVE_CSV','*.csv')]:
  count,fp=validation.fixture_fingerprint(native,pattern);declarations[key]=dict(pattern=pattern,files=count,fingerprint=fp);bindings[key]=str(native)
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=modules,expected_test_ids=ids,fixtures=declarations);validation.preflight(suite,bindings);write(controls/'suite.json',suite)
 manifest=dict(schema_version=2,windows_source_root=str(sdk),source_closure=closure,executable=file_record(Path(sys.executable)),app_ini=file_record(controls/'suite.json'),compiler=file_record(Path(sys.executable)),build_flags=dict(role='actual_python_reader_validation_over_native_DATA_fixtures',compiler_field_role='python_interpreter_legacy_manifest_slot',app_ini_role='python_validation_suite_declaration',windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),resolved_libraries=[file_record(p) for p in sorted(Path(sys.executable).parent.glob('*.dll'))],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')});manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])

 manifest['build_flags'].update(role='lossless_JSON_carrier_validation_over_actual_budget_stopped_model',python_actor_root='80059519dc15b9bd23c22456bf166a3903d7cec7',python_actor_package_fingerprint=suite['package_fingerprint'],SDK_source_closure_role='native SDK prerequisite only, separate Python actor pinned by Git and validation package fingerprint');manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write(controls/'runtime.json',manifest)
 git(controls,'add','-f','suite.json','runtime.json');git(controls,'commit','-qm','Bind actual JSON carrier to native source bytes and Python runtime')
 before=_fixture_snapshot(suite,bindings,maximum_file_bytes=2*1024**3,maximum_total_bytes=4*1024**3);write(output/'fixtures-before.json',before)
 args=['-B','-m','Scripts.StructTrain.TimeLearner.validation',str(controls/'suite.json'),'--output',str(output/'validation')]
 for k,v in bindings.items():args.extend(['--fixture',k+'='+v])
 result=execute(manifest,args,source,output/'process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=1800,lock_file=b/'locks/worker.lock',cooperative_capture=False);write(output/'process-result.json',result)
 after=_fixture_snapshot(suite,bindings,maximum_file_bytes=2*1024**3,maximum_total_bytes=4*1024**3);write(output/'fixtures-after.json',after);assert before==after and source_closure(sdk)==closure and validation.package_fingerprint()==suite['package_fingerprint'] and not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');verify_runtime(manifest)
 record=json.loads((output/'validation/result.json').read_bytes());assert result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured' and record['assertion_status']=='passed' and record['executed_tests']==5 and not any(record[k] for k in ('failures','errors','skipped'))
 write(output/'terminal.json',dict(carrier_checks_passed=True,tests=5,original_source_unchanged=True,strict_semantic_and_native_readback_required=True,scientific_verdict=None))
except BaseException as e:
 write(output/'exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
