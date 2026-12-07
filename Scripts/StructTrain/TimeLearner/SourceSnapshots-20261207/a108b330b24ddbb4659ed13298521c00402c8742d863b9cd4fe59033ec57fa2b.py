from pathlib import Path
import os,sys,json,copy,subprocess,hashlib,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('C:/Projects/TimeLearnerWorker');tools=b/'source-retained-alias-recovery-a1';sys.path.insert(0,str(tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
name='windows-elder-retained-physical-export-a2';out=b/'jobs'/name;controls=b/'controls/elder-retained-physical-export-a2';archive=b/'inputs/elder-single-sweep-a1';relative='s10-single-complete-sweep-branch-elder-a3/branch/native/train_stopped_state.json'
if len(sys.argv)>1 and sys.argv[1]=='prepare':
 from Scripts.StructTrain.TimeLearner import validation
 import unittest
 module='Scripts.StructTrain.TimeLearner.tests.test_portable_primary.RetainRegularAliasesTest';ids=[t.id() for t in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==2 and not any('_FailedTest' in i for i in ids)
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name+'/regular-alias-retention',package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures={});write(out/'alias-suite.json',suite);record=validation.run_suite(suite,{},out/'alias-validation');assert record['executed_tests']==2 and record['assertion_status']=='passed' and not any(record[k] for k in ('failures','errors','skipped'))
 restored=out/'restored';receipt=restore_native_bundle(archive/'bundle.json',restored,compatibility=RETAIN_ALIASES);write(out/'restoration.json',receipt)
 source=restored/relative;assert file_record(source)['sha256']=='57a8934db33b34ec819440f677a4cd1af6109df2813068356cec3ea55357cccd'
 package=load(source);assert package['kind']=='timelearner_stopped_state' and package['schema_version']==7 and package['certificate'] is None and package['model_revision']=='d26d9620dd453539c2446b41fcc2f07d971115bd045206b8dda7497f525d5caa'
 job=dict(kind='timelearner_native_physical_model_export_job',schema_version=1,implementation_id=package['implementation_id'],source_state=package);job['sha256']=digest(job)
 envelope=make_envelope(job,source,restored);write(restored/'physical-export-job.json',envelope)
 write(out/'prepared.json',dict(source_file=file_record(source),source_boundary={k:package[k] for k in ('kind','schema_version','state_kind','sha256','model_revision')},source_implementation=package['implementation_id'],resolved_job_sha256=job['sha256'],envelope=file_record(restored/'physical-export-job.json'),scientific_verdict=None));print(json.dumps(dict(prepared=True,scientific_verdict=None)));sys.exit(0)
assert not out.exists() and not controls.exists();out.mkdir();controls.mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
assert git(tools,'rev-parse','HEAD')=='a7ba969781bb8cdf50bdab3276985fad394cd84c'
native=b/'jobs/windows-frozen-physical-model-evaluation-data7-a2';assert load(native/'terminal.json')['native_checks_passed'];native_manifest=load(native/'runtime.json');cpp=b/'source-frozen-physical-model-evaluation-win-a2';assert source_closure(cpp)==native_manifest['source_closure'];proof=load(b/'jobs/windows-frozen-physical-model-evaluation-closed-build-audit-a2/audit.json');runtime=Path(native_manifest['executable']['path']).parent;console=runtime/'NeuroModelerConsole.exe';assert file_record(console)==proof['targets']['NeuroModelerConsole.exe']
inputs={str(f):file_record(f) for f in (archive/'primary.tar.xz',archive/'bundle.json')};closure=source_closure(tools)
python_manifest=dict(schema_version=2,windows_source_root=str(tools),source_closure=closure,executable=file_record(Path(sys.executable)),app_ini=file_record(archive/'bundle.json'),compiler=file_record(Path(sys.executable)),build_flags=dict(role='bounded_lossless_restore_and_production_checked_source_job_preparation',compiler_field_role='python_interpreter_legacy_manifest_slot',app_ini_role='verified_primary_bundle_manifest',windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),resolved_libraries=[file_record(f) for f in sorted(Path(sys.executable).parent.glob('*.dll'))],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
python_manifest['runtime_identity']=runtime_content_identity(python_manifest);python_manifest['runtime_fingerprint']=digest_json(python_manifest['runtime_identity'])
manifest=copy.deepcopy(native_manifest);manifest['executable']=file_record(console);manifest['loaded_process_files']=None;manifest['build_flags']['role']='actual_N4_Elder_retained_stopped_native_import_and_physical_DATA_roundtrip';manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
write(controls/'python-runtime.json',python_manifest);write(controls/'native-runtime.json',manifest);write(controls/'inputs.json',inputs);write(controls/'limits.json',dict(prepare=dict(memory_bytes=24*1024**3,wall_seconds=1800),native=dict(memory_bytes=16*1024**3,wall_seconds=1800),tasks=32,expected_model_revision='d26d9620dd453539c2446b41fcc2f07d971115bd045206b8dda7497f525d5caa',original_train_outcome='owned_native_disk_budget',scientific_verdict=None));(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n');(controls/'SCOPE.txt').write_text('Restore full previously verified M40 CAS primary through production portable_primary; no new Train. Native Console imports original schema7 stopped source and performs physical DATA export/import roundtrip. DATA-only source proof boundary, no recognition conversion, threshold tuning, full scientific Test, certificate or training completion inferred. NativeRoot28/Pulse5f8 and newScriptsRooted2 are explicit separate roles; targeted native7 prerequisite, original failed247 gate remains. Original Elder sources untouched. All heavy restored/output files stay private cache and external archive.\n')
git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'config','core.autocrlf','false');git(controls,'add','-f','.');git(controls,'commit','-qm','Declare actual native import of preserved Elder N4 stopped model through complete source file')
write(out/'controls.json',dict(commit=git(controls,'rev-parse','HEAD'),directory=str(controls)));passed=False
try:
 prep=execute(python_manifest,['-B','-X','utf8',str(controls/'producer.py'),'prepare'],tools,out/'prepare-process',memory_bytes=24*1024**3,maximum_processes=32,maximum_wall_seconds=1800,lock_file=b/'locks/worker.lock',cooperative_capture=False);write(out/'prepare-process-result.json',prep);assert prep['execution']=='completed' and prep['all_processes_closed'] and prep['validity']=='valid' and prep['runtime_provenance']=='loaded_files_captured',prep
 prepared=load(out/'prepared.json');assert prepared['source_file']['size']==958170225
 for k,v in manifest['loader_environment'].items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
 result=execute(manifest,['--timelearner-physical-model-export',str(out/'restored/physical-export-job.json'),'--timelearner-output',str(out/'native')],runtime,out/'native-process',memory_bytes=16*1024**3,maximum_processes=32,maximum_wall_seconds=1800,lock_file=b/'locks/worker.lock',cooperative_capture=True);write(out/'native-process-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'] and result['validity']=='valid' and result['runtime_provenance']=='loaded_files_captured',result
 record=load(out/'native/execution.json');model=load(out/'native/model.json');audit=audit_physical_model_data(model);assert record['physical_roundtrip_verified'] and model['source_boundary']==prepared['source_boundary'] and record['job_sha256']==prepared['resolved_job_sha256'] and audit['model_revision']=='d26d9620dd453539c2446b41fcc2f07d971115bd045206b8dda7497f525d5caa';assert model['certificate'] is None and model['conversion_record'] is None;write(out/'data-audit.json',audit)
 assert {str(f):file_record(f) for f in (archive/'primary.tar.xz',archive/'bundle.json')}==inputs and source_closure(tools)==closure and source_closure(cpp)==native_manifest['source_closure'];write(out/'inputs-after.json',inputs);assert file_record(Path(prepared['source_file']['path']))==prepared['source_file'];passed=True
except Exception as error:
 write(out/'exception.json',dict(reason=type(error).__name__+': '+str(error),traceback=traceback.format_exc()));raise
finally:write(out/'terminal.json',dict(native_import_and_DATA_roundtrip_passed=passed,recognition_test_done=False,scientific_worker_admitted=False,original_train_outcome_unchanged=True,scientific_verdict=None))
print(json.dumps(dict(job=name,passed=passed,controls=git(controls,'rev-parse','HEAD'),model_revision=audit['model_revision'],physical_roundtrip_verified=record['physical_roundtrip_verified'],model_bytes=(out/'native/model.json').stat().st_size,recognition_test_done=False,scientific_verdict=None)))
