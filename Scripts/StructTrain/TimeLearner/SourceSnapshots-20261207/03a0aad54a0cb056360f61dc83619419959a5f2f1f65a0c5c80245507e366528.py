from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,os,shutil,subprocess,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);source=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
from Scripts.StructTrain.TimeLearner.cold_budget import coverage,declare_candidate_limit
from Scripts.StructTrain.TimeLearner.prepared_count_training import factor_control_job,run
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def role_runtime(original,role):
 r=deepcopy(original);r['windows_backend']=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py');r['build_flags']=dict(r['build_flags'],role=role,windows_backend_sha256=r['windows_backend']['sha256']);r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);return r
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 r=load(c/'request.json');assert r['study_order']==[8,24]and file_record(Path(r['source_job']))['sha256']==r['source_job_sha256']and file_record(Path(r['source_initial']))['sha256']==r['source_initial_sha256']
 for name in ['classic-third-pulse-sensitivity-dn32','Classic-third-pulse-figures-do13']:
  parent=b/'controls'/name;assert not live(api,k,load(parent/'owner.json'))and (parent/'terminal.json').is_file()
 for job_name in ['classic-policy4-third-pulse-eight-dn32','native-dimension-lifecycle-closure-dn31']:
  assert all(not live(api,k,load(p))for p in (b/'jobs'/job_name).rglob('owned-process.json'))
 assert not live(api,k,load(b/'controls/Classic-third-pulse-figures-do13/render-process/owned-process.json'))
 sdk=Path(r['sdk_source']);runtime=role_runtime(load(Path(r['runtime'])),'matched_candidate_cap_native');assert source_closure(sdk)==runtime['source_closure']and runtime['source_closure']['root']['head']==r['sdk_root']
 assert runtime['executable']['sha256']=='4718804b91b715c06732a0c9110f94314caffcb98595b62eab6ec16eaca4a517'
 analysis=role_runtime(load(b/'controls/heldout-report-isolated-dm5/runtime.json'),'candidate_cap_declaration_checks_and_full_primary_audit');write(c/'analysis-runtime.json',analysis)
 with _environment({key:analysis['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  tested=execute(analysis,['-B',str(c/'tests.py'),str(c)],c,c/'tests-process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=r['test_wall_seconds'],lock_file=c/'tests.lock',cooperative_capture=False)
 write(c/'tests-process-result.json',tested);assert tested['execution']=='completed'and tested['returncode']==0 and tested['all_processes_closed']and load(c/'tests-result.json')['successful'],'declaration_checks_failed_before_Train'
 original=load(Path(r['source_job']));initial=load(Path(r['source_initial']));assert initial['training_started']is False and initial['identity']['sha256']=='5c97864335ce7cc91a3bcd071514e2bceb8b88e38aa122e055d8306881450964'
 assert not original['configuration']['model']['branch']and original['configuration']['model']['normalization']=='N0'and original['configuration']['search']['maximum_n0_length_proposals']==4
 assert all(i==dict(attachment=1,resistance=86000000,synapses=1)for i in original['configuration']['model']['inputs'])
 (c/'artifacts').mkdir();plans={};jobs={}
 for cap in r['study_order']:
  key=str(cap);control=b/'controls'/r['job_ids'][key];assert not control.exists()and not(b/'jobs'/r['job_ids'][key]).exists();control.mkdir();(control/'input').mkdir()
  for name,path in [('original-job.json',Path(r['source_job'])),('initial-state.json',Path(r['source_initial']))]:shutil.copyfile(path,control/'input'/name)
  job=declare_candidate_limit(original,run_id=r['run_ids'][key],candidates_per_input=cap);factor=factor_control_job(job);write(control/'job.json',job);write(control/'factor-job.json',factor);write(control/'runtime.json',runtime)
  spec=dict(kind='timelearner_count_candidate_limit_training',schema_version=1,python_source=str(source),python_root=r['tool_root'],sdk_source=str(sdk),original_job=file_record(control/'input/original-job.json'),source_initial_state=file_record(control/'input/initial-state.json'),job_file=file_record(control/'job.json'),factor_job_file=file_record(control/'factor-job.json'),run_id=r['run_ids'][key],maximum_synapses=128,maximum_candidates_per_input=cap,output=str(b/'jobs'/r['job_ids'][key]),worker_sha256=file_record(source/'Scripts/StructTrain/TimeLearner/prepared_count_training.py')['sha256'],native_memory_bytes=r['native_memory_bytes'],native_wall_seconds=39600,preflight_wall_seconds=900,minimum_free_bytes=r['minimum_free_bytes'],maximum_output_bytes=r['maximum_output_bytes_per_case'])
  write(control/'specification.json',spec);plans[key]=control;jobs[key]=job
 def condition(caps):
  cfgs=[]
  for cap in caps:
   cfg=deepcopy(jobs[str(cap)]['configuration']);cfg.pop('run_id');cfgs.append(cfg)
  payloads=dict(algorithm=dict(implementation_id=original['implementation_id'],runtime_content=runtime_content_identity(runtime)),model_spec=original['configuration']['model'],storage_profiles=dict(profile_archives=original['profile_archives']),initial_state=dict(effective_model_revision=initial['identity']['sha256'],parameters=initial['parameters'],dynamics_checkpoint=False),training_plan=dict(ordered_cases=cfgs),input_data=dict(stimulus_profile=original['configuration']['stimulus_profile']),presentation_protocol=dict(native_declared_measurement=True,assigned_impulse_maximum=True),calibration_spec=dict(performed_during_Train=False),evaluation_spec=dict(primary_endpoints=['per_input_coverage','measured_residuals','all_input_certificate','actual_budgets'],new_positive_classes=0),execution_policy=dict(per_case_native_wall_seconds=39600,per_case_training_wall_seconds=32400,per_case_native_memory_bytes=r['native_memory_bytes']),randomness_spec=dict(independent_stochastic_repetitions=False))
  objects={role:artifact(role,value)for role,value in payloads.items()};descriptor=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{role:value['sha256']for role,value in objects.items()});assert ConditionSpec.loads(descriptor.dumps())==descriptor
  refs={}
  for role,value in objects.items():
   path=c/'artifacts'/(value['sha256']+'.json');raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
   if path.exists():assert path.read_bytes()==raw
   else:path.write_bytes(raw)
   refs[role]=dict(artifact_sha256=value['sha256'],file=file_record(path))
  return dict(condition=descriptor.to_object(),fingerprint=descriptor.fingerprint,artifacts=refs,descriptor_integrity_only=True,scientific_verdict=None)
 conditions=dict(cases={str(cap):condition([cap])for cap in r['study_order']},matrix=condition(r['study_order']));assert len({row['fingerprint']for row in conditions['cases'].values()})==2;write(c/'conditions.json',conditions)
 write(c/'declared-cases.json',{key:dict(controls=str(path),specification=file_record(path/'specification.json'),job=file_record(path/'job.json'),factor=file_record(path/'factor-job.json'),coverage=coverage(jobs[key]))for key,path in plans.items()})
 git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('add','conditions.json','declared-cases.json');git('commit','-qm','Bind both candidate limits and condition fingerprints before native preflight');git('bundle','create',str(c/'declared-controls.bundle'),'--all')
 completed=[]
 for cap in r['study_order']:
  control=plans[str(cap)];write(c/('cap'+str(cap)+'-starting.json'),dict(cap=cap,controls=str(control),job_sha256=jobs[str(cap)]['sha256'],condition_fingerprint=conditions['cases'][str(cap)]['fingerprint']))
  run(control);output=Path(load(control/'specification.json')['output']);assert all(not live(api,k,load(p))for p in output.rglob('owned-process.json'))
  with _environment({key:analysis['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
   audited=execute(analysis,['-B',str(c/'audit.py'),str(c),str(control)],c,control/'audit-process',memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=r['audit_wall_seconds'],lock_file=c/'audit.lock',cooperative_capture=False)
  write(control/'audit-process-result.json',audited);assert audited['execution']=='completed'and audited['returncode']==0 and audited['all_processes_closed'],'complete_primary_audit_failed'
  proof=load(control/'full-primary-audit.json');assert proof['training_outcome']in ('exact','search_unresolved','budget_exhausted','external_stop','invalid_observation','invalid_model')
  row=dict(cap=cap,output=str(output),full_primary_audit=file_record(control/'full-primary-audit.json'),training_outcome=proof['training_outcome'],completed_boundary=proof['completed_boundary'],recognition_not_yet_evaluated=True,scientific_verdict=None);write(c/('cap'+str(cap)+'-completed.json'),row);completed.append(row)
 write(c/'terminal.json',dict(kind='timelearner_Classic_candidate_cap_pair_closed',schema_version=1,cases=completed,all_native_and_audit_processes_closed=True,source_Train_not_resumed=True,threshold_not_selected=True,new_positive_classes=0,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as error:write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),new_Train_started_only_if_preconditions_passed=True,scientific_verdict=None));raise
