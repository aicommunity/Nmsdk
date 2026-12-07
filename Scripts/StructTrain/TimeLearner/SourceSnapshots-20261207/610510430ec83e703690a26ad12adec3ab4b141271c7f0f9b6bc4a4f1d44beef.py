from pathlib import Path
import ast,copy,json,os,shutil,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-two-sweep-win-g2';head='65fa411969a7c60b27cedb73e6e72c39854d2229';sdk=b/'source-measured-count-native-win-a3'
 def git(*a,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*a],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all')
 sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.prepared_count_training import doubled_sweep_count_job,factor_control_job
 from Scripts.StructTrain.TimeLearner.pipeline_condition import _semantic
 from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
 accepted=b/'controls/windows-count-two-sweep-validation-g2/terminal.json';proof=json.loads(accepted.read_bytes());assert proof['passed']and proof['process']['all_processes_closed']and proof['validation']['executed_tests']==11 and not proof['validation']['skipped']and proof['source_root']==head
 prior=b/'controls/windows-branch-measured-count-M4-a3';oldspec=json.loads((prior/'specification.json').read_bytes());original=prior/'job.json';assert file_record(original)==oldspec['job_file'];source=json.loads(original.read_bytes())
 previous=b/'controls/windows-measured-count-predecessor-matrix-e1';assert previous.exists()
 native_old=b/'jobs/windows-branch-measured-count-M4-a3/train';oldprocess=json.loads((native_old/'process-result.json').read_bytes());assert oldprocess['execution']=='completed'and oldprocess['all_processes_closed']
 name='windows-branch-count-two-sweeps-g2';c=b/'controls'/name;output=b/'jobs'/name;assert not c.exists()and not output.exists();assert shutil.disk_usage(b).free>27*1024**3;c.mkdir()
 def write(p,v):
  with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 job=doubled_sweep_count_job(source,'measured-count-proposal/20261123/branch/M4/two-sweeps-g2');factor=factor_control_job(job)
 original_runtime=json.loads((prior/'runtime.json').read_bytes());runtime=copy.deepcopy(original_runtime);assert source_closure(sdk)==runtime['source_closure']
 backend=file_record(actor/'Scripts/StructTrain/TimeLearner/windows_process.py');assert backend['sha256']==runtime['windows_backend']['sha256'];runtime['windows_backend']=backend;runtime['build_flags']['windows_backend_sha256']=backend['sha256'];runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);assert runtime['runtime_identity']==original_runtime['runtime_identity'],'physical_runtime_content_changed'
 for n,v in [('job.json',job),('factor-job.json',factor),('runtime.json',runtime)]:write(c/n,v)
 omitted=[];semantic=_semantic({k:v for k,v in job.items()if k!='sha256'},omitted)
 payloads=dict(algorithm=dict(implementation_id=job['implementation_id'],owner_class=job['owner_class'],native_runtime_content=runtime['runtime_identity']),model_spec=dict(declaration=semantic['configuration']['model']),storage_profiles=dict(archives=semantic['profile_archives']),initial_state=dict(policy='declared_cold_model',model=semantic['configuration']['model']),training_plan=dict(complete_declaration=semantic),input_data=dict(initial_isi=job['configuration']['model']['initial_isi'],sample_id=job['configuration']['sample_id']),presentation_protocol=dict(training=semantic['configuration'],preflight='native_cold_graph_and_additional_synapse_factor'),calibration_spec=dict(selected=False,downstream_protocol='separate_actual_threshold_confirmation'),evaluation_spec=dict(configured_in_this_training_attempt=False,downstream_declared_separately=True),execution_policy=dict(calculate_mode=job['calculate_mode'],structure_build_mode=job['structure_build_mode'],maximum_model_ticks=job['maximum_model_ticks'],maximum_wall_seconds=job['configuration']['maximum_wall_seconds'],native_wall_seconds=79200),randomness_spec=dict(stimulus_profile=job['configuration']['stimulus_profile'],independent_seed_replicates_attested=False))
 artifacts={k:artifact(k,v)for k,v in payloads.items()};condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256']for k,v in artifacts.items()});artifact_map={v['sha256']:v for v in artifacts.values()};assert ConditionSpec.loads(condition.dumps())==condition and set(condition.resolve(artifact_map))==set(payloads)
 write(c/'condition.json',dict(kind='timelearner_standalone_count_budget_condition',schema_version=1,condition=condition.to_object(),condition_fingerprint=condition.fingerprint,artifacts=artifact_map,omitted_metadata_paths=omitted,effective_native_admission_pending=True,managed_pipeline_binding_not_claimed=True,scientific_verdict=None))
 initial=b/'jobs/windows-branch-measured-count-M4-a3/preflight/native/initial-state.json'
 spec=dict(kind='timelearner_count_two_sweep_training',schema_version=1,python_source=str(actor),python_root=head,sdk_source=str(sdk),original_job=file_record(original),job_file=file_record(c/'job.json'),factor_job_file=file_record(c/'factor-job.json'),run_id=job['configuration']['run_id'],maximum_synapses=128,output=str(output),worker_sha256=file_record(actor/'Scripts/StructTrain/TimeLearner/prepared_count_training.py')['sha256'],native_memory_bytes=16*1024**3,native_wall_seconds=79200,preflight_wall_seconds=900,minimum_free_bytes=10*1024**3,maximum_output_bytes=16*1024**3,source_initial_state=file_record(initial));write(c/'specification.json',spec)
 write(c/'comparison-declaration.json',dict(source_job=file_record(original),source_native_process=file_record(native_old/'process-result.json'),source_runtime=file_record(prior/'runtime.json'),new_job=file_record(c/'job.json'),runtime_content_unchanged=True,cold_model_and_physics_unchanged=True,changed_fields=['configuration/run_id','configuration/search/maximum_sweeps','configuration/search/maximum_probes','configuration/maximum_wall_seconds','sha256'],maximum_sweeps=[1,2],maximum_probes=[160,320],configuration_wall_seconds=[32400,64800],candidate_allowance_per_input=24,not_a_stochastic_replicate=True,not_warm_continuation=True,scientific_verdict=None))
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,os,shutil,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());base=Path(d['base']);sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.prepared_count_training import run
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
 p=c/'state.new';p.write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n');os.replace(p,c/'state.json')
def guard():
 assert not(c/'cancel.request').exists()and time.monotonic()-started<d['maximum_whole_attempt_wall_seconds'],'whole_attempt_cancel_or_budget'
 assert all(file_record(Path(r['path']))==r for r in d['bound_files']),'sealed_input_changed'
 assert source_closure(Path(d['sdk']))==read(c/'runtime.json')['source_closure'],'fixed_sdk_changed'
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-predecessor-matrix-e1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20,check=True);return json.loads(r.stdout.decode('utf-8-sig'))
try:
 started=time.monotonic();api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 helper_path=base/'source-measured-count-native-win-a2/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py';module=importlib.util.spec_from_file_location('two_sweep_kernel_verification',helper_path);helper=importlib.util.module_from_spec(module);module.loader.exec_module(helper)
 previous=Path(d['previous_controls']);state('waiting-for-predecessor-matrix-and-kernel-closure')
 while True:
  guard();assert time.monotonic()-started<10800,'predecessor_wait_budget_exhausted'
  assert not(previous/'orchestration-exception.json').exists(),'predecessor_matrix_failed_no_new_Train'
  p=previous/'orchestration-terminal.json'
  if p.exists():
   terminal=read(p);assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['cases']==14 and terminal['trials']==28 and terminal['protocol_consistency_verified'],'predecessor_protocol_not_accepted_no_new_Train'
   observed=task()
   if observed['state']==3 and observed['instances']==0:
    assert observed['last_result']==0;matrix=read(previous/'matrix-manifest.json');assert len(matrix['cases'])==14;checks=[]
    for case in matrix['cases']:
     leaf=Path(case['output']);process=read(leaf/'process-result.json');assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured';kernel=helper.verify_original_kernel(read(leaf/'process/owned-process.json'));checks.append(dict(case=case['id'],process=file_record(leaf/'process-result.json'),kernel=kernel))
    write(c/'previous-matrix-closure.json',dict(task=observed,terminal=file_record(p),closed_native_cases=checks,all_fourteen_native_groups_closed=True,scientific_verdict=None));break
  time.sleep(20)
 guard();assert d['maximum_whole_attempt_wall_seconds']-(time.monotonic()-started)>82200,'insufficient_remaining_Train_attempt_budget'
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>=18*1024**3,'native_Train_memory_headroom';assert shutil.disk_usage(base).free>=26*1024**3,'native_Train_disk_headroom'
 write(c/'resource-admission.json',dict(available_physical_bytes=int(memory.available_physical),free_disk_bytes=shutil.disk_usage(base).free,native_memory_bytes=16*1024**3,maximum_output_bytes=16*1024**3,min_free_disk_bytes=10*1024**3,whole_attempt_seconds=d['maximum_whole_attempt_wall_seconds'],native_wall_seconds=79200,scientific_verdict=None));state('preflight-and-new-cold-two-sweep-Train')
 run(c);guard();terminal=read(Path(d['output'])/'terminal.json');assert terminal['execution']=='completed'and terminal['full_primary_audit_complete']is False
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='pending_full_primary_audit',training_outcome=terminal['training_outcome'],completed_boundary=terminal['completed_boundary'],full_primary_audit_complete=False,classification_complete=False,condition_fingerprint=d['condition_fingerprint'],maximum_sweeps=2,maximum_probes=320,not_warm_continuation=True,scientific_verdict=None));state('closed-new-Train-needs-full-primary-audit-and-recognition')
except BaseException as error:write(c/'orchestration-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),no_automatic_retry=True,scientific_verdict=None));raise
'''
 ast.parse(supervisor);(c/'supervisor.py').write_bytes(supervisor.encode());bound=[file_record(p)for p in(c/'supervisor.py',c/'job.json',c/'factor-job.json',c/'specification.json',c/'runtime.json',c/'comparison-declaration.json',c/'condition.json',original,initial,accepted)]
 write(c/'orchestration.json',dict(kind='timelearner_two_sweep_count_after_predecessor_queue',schema_version=1,name=name,base=str(b),actor=str(actor),root=head,sdk=str(sdk),output=str(output),previous_controls=str(previous),bound_files=bound,maximum_whole_attempt_wall_seconds=93600,condition_fingerprint=condition.fingerprint,source_validation=file_record(accepted),training_started=False,scientific_verdict=None))
 (c/'.gitattributes').write_bytes(b'* -text\n');line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_bytes(('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n').encode('ascii'))
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Seal two-sweep cold count experiment after predecessor protocol and native closure',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert'windows-long-threshold-independent-audit-a2'in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT26H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig');p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));write(c/'dispatch.json',task)
 print(json.dumps(dict(queued=True,job=name,controls_commit=commit,source_root=head,SDK_source_root='80330fc51c4713c7bd1936be98e43ec0217b2337',new_job_sha256=job['sha256'],condition_fingerprint=condition.fingerprint,task=task,waits_for='windows-measured-count-predecessor-matrix-e1',training_started=False,declaration_tests_passed=11,cold_graph_comparison_required=True,maximum_sweeps=2,maximum_probes=320,maximum_candidates_per_input=24,maximum_whole_attempt_wall_seconds=93600,native_wall_seconds=79200,scientific_verdict=None)))
except BaseException as error:print(json.dumps(dict(queued=False,reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
