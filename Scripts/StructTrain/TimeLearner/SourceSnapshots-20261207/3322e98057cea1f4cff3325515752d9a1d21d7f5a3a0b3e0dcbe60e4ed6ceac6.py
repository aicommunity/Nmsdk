from pathlib import Path
import copy,hashlib,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-native-win-a2'
 sys.path.insert(0,str(source));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job,factor_control_job
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(root,*args):
  return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),*args],
   env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1'),
   stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git(source,'rev-parse','HEAD')=='17ea413eeca88c695d70d4fa900caa1b988abbb4'
 assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 baseline_controls=b/'controls/windows-branch-count-m4-a3'
 spec_path=baseline_controls/'specification.json';spec=json.loads(spec_path.read_bytes())
 assert file_record(spec_path)['sha256']=='34e80f66da4bb0e42ffdc51db480fd6da9c43b6f7cda425a1084df5f8236b330'
 original_path=Path(spec['original_job']['path']);baseline_path=Path(spec['job_file']['path'])
 assert file_record(original_path)==spec['original_job'] and file_record(baseline_path)==spec['job_file']
 original=json.loads(original_path.read_bytes());baseline=json.loads(baseline_path.read_bytes())
 assert baseline==matched_count_job(original,baseline['configuration']['run_id'],maximum_synapses=128)
 baseline_output=Path(spec['output']);initial_path=baseline_output/'preflight/native/initial-state.json'
 initial=json.loads(initial_path.read_bytes());execution_path=baseline_output/'train/native/execution.json'
 execution=json.loads(execution_path.read_bytes())
 assert execution['sha256']==sha({k:v for k,v in execution.items() if k!='sha256'})
 assert execution['job_sha256']==baseline['sha256']
 assert initial['training_started'] is False and initial['dynamics_checkpoint'] is False
 assert initial['identity']['valid'] and initial['identity']['sha256']==sha(initial['identity']['model'])
 run_id='measured-count-proposal/20261122/branch/M4/train-a1'
 job=matched_count_job(original,run_id,maximum_synapses=128);factor=factor_control_job(job)
 expected=copy.deepcopy(baseline);expected['configuration']['run_id']=run_id
 expected['sha256']=sha({k:v for k,v in expected.items() if k!='sha256'})
 assert job==expected and job['configuration']['model']['branch'] and job['configuration']['model']['normalization']=='N0'
 validate_job('train',job);validate_job('preflight',factor)
 c=b/'controls/windows-branch-measured-count-comparison-a1';assert not c.exists();c.mkdir();(c/'input').mkdir()
 originals={str(p):file_record(p) for p in (spec_path,original_path,baseline_path,initial_path,execution_path)}
 for name,p in [('original-N1-job.json',original_path),('baseline-N0-job.json',baseline_path),('baseline-initial-state.json',initial_path)]:
  (c/'input'/name).write_bytes(p.read_bytes());assert file_record(c/'input'/name)['sha256']==file_record(p)['sha256']
 def write(name,value):(c/name).write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
 write('job.json',job);write('factor-job.json',factor)
 declaration=dict(kind='timelearner_matched_measured_count_training_declaration',schema_version=1,
  prepared=True,started=False,native_worker_admitted=False,run_id=run_id,
  producer_source=str(source),producer_root='17ea413eeca88c695d70d4fa900caa1b988abbb4',
  proposed_pulse='b03e13857cd7656a8ff1ff3162d28b25e90bb5a4',
  baseline_sdk_root='bd9ea23aedd3520c2695fc6cb1d083921053f888',baseline_pulse='1c8d0112061cb9025ef9205b0d8d735d62fcbe39',
  unchanged_rdk='561986e9f336ee5914e2d119de90b005e06f3639',unchanged_Bin='8cb6dba07b30432272984c8ce3136b48ad06f064',
  source_records=originals,baseline_job_sha256=baseline['sha256'],new_job_sha256=job['sha256'],
  initial_model_revision_expected=initial['identity']['sha256'],baseline_effective_initial_nodes=len(initial['identity']['model']['nodes']),
  original_training_outcome=execution.get('training_outcome'),original_completed_boundary=execution.get('completed_boundary'),
  preserved_configuration_except_run_id=True,allowed_configuration_changes=['run_id'],
  declared_algorithm_factor='N0 measured compatible-geometry count proposal instead of neighbour-only priority',
  pure_preparation_schema_checks_completed=True,effective_new_preflight_pending=True,
  full_initial_native_reference_response_comparison_required=True,
  required_native_gate=dict(output=str(b/'jobs/windows-measured-count-native114-a2'),expected_tests=114,require_actual_passed_JUnit_and_closed_kernel=True),
  runtime_and_condition_fingerprint_pending_accepted_SDK=True,
  parameters=dict(pulse_count=4,frequency_hz=job['configuration']['model']['frequency_hz'],maximum_synapses=128,
   search=job['configuration']['search'],maximum_model_seconds=job['configuration']['maximum_model_seconds'],
   maximum_wall_seconds=job['configuration']['maximum_wall_seconds']),
  Cpp_production_diff_verified_locally=dict(root_App_changed_paths=[],Pulse_changed_paths=[
   'Core/TimeLearner/BoundedTraining.cpp','Core/TimeLearner/MeasuredSynapseCountSearch.cpp','Core/TimeLearner/MeasuredSynapseCountSearch.h'],
   physical_component_changes=[],new_explicit_component_class_added=False),
  next_operation='Verify SDK/native gate, seal runtime and scientific condition, perform native preflight and Ns2 control, then bounded Train',
  scientific_verdict=None)
 write('comparison-declaration.json',declaration)
 (c/'prepare.py').write_bytes(Path(__file__).read_bytes());(c/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
 git(c,'init','-q');git(c,'config','user.name','TimeLearner Agent');git(c,'config','user.email','timelearner@local')
 git(c,'add','-f','.');git(c,'commit','-qm','Declare comparable measured-count Branch experiment before native admission')
 assert {p:file_record(Path(p)) for p in originals}==originals
 print(json.dumps(dict(prepared=True,started=False,native_worker_admitted=False,controls=str(c),controls_commit=git(c,'rev-parse','HEAD'),
  job_sha256=job['sha256'],baseline_job_sha256=baseline['sha256'],initial_model_revision_expected=initial['identity']['sha256'],
  expected_initial_nodes=len(initial['identity']['model']['nodes']),mathematical_configuration_unchanged=True,
  full_native_reference_comparison_required=True,effective_new_preflight_pending=True,
  native_gate_pending=True,condition_pending_runtime_seal=True,scientific_verdict=None)))
except BaseException as error:print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
