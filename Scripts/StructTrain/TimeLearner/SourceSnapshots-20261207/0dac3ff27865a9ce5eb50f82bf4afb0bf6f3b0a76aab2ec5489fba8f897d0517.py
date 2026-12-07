from pathlib import Path
import ast,base64,json,shutil,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 api,k=_kernel();_source_snapshot(actor,'75110fa16336416f15adf7f2ea2cd8b17051b521')
 names=['Classic-cap8-baseline-midgap-confirmation-ea4','Classic-cap8-native-repeat-after-confirmation-ea13','Classic-cap8-frozen-third-and-grid-after-repeat-ea19','Classic-cap24-primary-DATA-and-conversion-after-cap8-ec3','Classic-cap24-baseline-midgap-confirmation-ec5','Classic-cap24-native-repeat-after-confirmation-ec11']
 names.append('Classic-cap8-resume-midgap-confirmation-ej13')
 old={}
 for n in names:
  d=b/'controls'/n;owner=load(d/'owner.json');assert not live(api,k,owner)and(d/'exception.json').is_file();old[n]=dict(owner=owner,exception=file_record(d/'exception.json'),controls_commit=subprocess.check_output(['git','-C',str(d),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip())
 previous=b/'controls'/names[0];q=load(previous/'request.json');c=b/'controls'/'Classic-cap8-resume-backend-location-ej22';assert not c.exists();c.mkdir()
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 q.update(actor=str(actor),actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',candidate_job='classic-cap8-data3-midgap-ej22',confirmation_job='classic-cap8-data3-confirmation8-ej22')
 for n in ['stimuli.json','parent-training-condition.json']:shutil.copyfile(previous/n,c/n)
 (c/'training-condition-artifacts').mkdir();copied={}
 for role,record in q['parent_artifacts'].items():
  p=Path(record['path']);assert file_record(p)==record;dest=c/'training-condition-artifacts'/p.name;shutil.copyfile(p,dest);copied[role]=file_record(dest)
 q['parent_artifacts']=copied
 from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 old_runtime=load(Path(q['runtime_manifest']['path']));new_runtime=dict(old_runtime);backend=file_record(actor/'Scripts/StructTrain/TimeLearner/windows_process.py');assert backend['sha256']==old_runtime['windows_backend']['sha256']and backend['size']==old_runtime['windows_backend']['size']
 new_runtime['windows_backend']=backend;assert runtime_content_identity(new_runtime)==runtime_content_identity(old_runtime)and digest_json(runtime_content_identity(new_runtime))==old_runtime['runtime_fingerprint'];verify_runtime(new_runtime)
 write(c/'runtime-backend-location.json',new_runtime);q['runtime_manifest']=file_record(c/'runtime-backend-location.json');write(c/'request.json',q)
 write(c/'backend-location-proof.json',dict(old_runtime=file_record(Path(load(previous/'request.json')['runtime_manifest']['path'])),old_backend=old_runtime['windows_backend'],new_backend=backend,backend_bytes_identical=True,runtime_content_identity_unchanged=True,runtime_fingerprint=old_runtime['runtime_fingerprint'],original_runtime_file_unchanged=True,no_existing_job_modified=True,scientific_verdict=None))
 write(c/'recovery.json',dict(kind='actual_completed_baseline_postprocessing_recovery',schema_version=1,closed_predecessors=old,source_baseline=q['baseline_job'],original_error='caller omitted the actual signed job digest after evaluation.prepare; native baseline and prepared source audit completed',native_baseline_repeated=False,threshold_rule_unchanged=True,source_Train_unchanged=True,only_new_native_phases=['one_native_threshold_candidate','confirmation8'],followup_repeat_and_grid_not_yet_requeued=True,scientific_verdict=None))
 worker=r'''from pathlib import Path
import copy,ctypes as C,datetime,importlib.util,json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,RULE
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run as make_threshold
from Scripts.StructTrain.TimeLearner import prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
observer=Path(q['observer']);assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';mn='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(mn,observer);mod=importlib.util.module_from_spec(sp);sys.modules[mn]=mod;sp.loader.exec_module(mod)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();begun=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
records={n:file_record(c/n)for n in ['worker.py','request.json','stimuli.json','parent-training-condition.json']};records.update({str(Path(v['path']).relative_to(c)):v for v in q['parent_artifacts'].values()})
def guard():
 assert time.monotonic()-begun<q['maximum_whole_seconds'],'recognition_sequence_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v,'recognition_controls_changed'
 for n in ['runtime_manifest','source_full_audit','producer_request']:assert file_record(Path(q[n]['path']))==q[n],'recognition_source_binding_changed'
def wait_note(phase,**extra):
 p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),phase=phase,**extra))+'\n');os.replace(p,c/'waiting.json')
def capacity():
 start=time.monotonic()
 while True:
  guard();memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
  if memory.available_physical>=10*1024**3 and shutil.disk_usage(b).free>=3*1024**3:return
  assert time.monotonic()-start<q['maximum_wait_seconds'],'recognition_capacity_wait_budget';wait_note('waiting_for_capacity',available_physical_bytes=memory.available_physical);time.sleep(30)
def closed_native(output):
 p=load(output/'process-result.json');assert p['execution']=='completed'and p['all_processes_closed']and p['runtime_provenance']=='loaded_files_captured'
 assert all(not live(api,k,load(x))for x in(output/'process').rglob('owned-process.json'))
def job_for(name,model):
 stimulus=load(c/'stimuli.json');rows=copy.deepcopy(stimulus['patterns'])
 for i,row in enumerate(rows):row.update(run_id=name,trial_id=name+'/trial-'+str(i))
 target=next(v['pattern_isi']for v in rows if v['label']=='target');assert model['configuration']['model']['initial_isi']==target and model['configuration']['model']['frequency_hz']==2000
 return dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearner',implementation_id=model['implementation_id'],maximum_model_ticks=sum(round(v['duration']*2000)+4 for v in rows),run_id=name,coverage_policy='per_trial_windows',criterion=stimulus['criterion'],trials=rows)
def bind_condition(name,model,job):
 parent=ConditionSpec.loads(json.dumps(load(c/'parent-training-condition.json')));payloads={role:load(Path(v['path']))['payload']for role,v in q['parent_artifacts'].items()}
 payloads.update(input_data=dict(patterns=load(c/'stimuli.json')['patterns']),presentation_protocol=dict(frequency_hz=2000,reset_policy='reset_per_trial',duration_seconds=2,complete_observation_required=True),calibration_spec=dict(protocol=q['protocol'],rule=q['rule'],original_nonspiking_threshold=100,one_native_candidate=True,actual_confirmation_required=True),evaluation_spec=dict(coverage_policy=job['coverage_policy'],criterion=job['criterion'],record_actual_LT_and_soma=True,model_revision=model['model_revision']),execution_policy=dict(native_memory_bytes=8*1024**3,native_wall_seconds=3600,automatic_retry=False))
 artifacts={role:artifact(role,payload)for role,payload in payloads.items()};condition=ConditionSpec(controller_version=parent.controller_version,amplitude_goal=parent.amplitude_goal,**{role:v['sha256']for role,v in artifacts.items()});condition.resolve({v['sha256']:v for v in artifacts.values()});assert ConditionSpec.loads(condition.dumps())==condition;write(c/(name+'-condition.json'),dict(condition=condition.to_object(),fingerprint=condition.fingerprint,artifacts=artifacts,parent_training_condition=q['parent_condition_fingerprint'],actual_model_revision=model['model_revision'],descriptor_integrity_only=True,scientific_verdict=None));return condition.fingerprint
def evaluate(path,name):
 guard();capacity();model=load(path);audit_physical_model_data(model,frozen=True);before=file_record(path);job=job_for(name,model);fingerprint=bind_condition(name,model,job)
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=name,source_data=before,runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk'],worker_origin=dict(root_commit=q['actor_commit'],path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job);p=c/(name+'-plan.json');write(p,plan);controls=evaluation.prepare(p);write(c/(name+'-starting.json'),dict(controls=str(controls),model_revision=model['model_revision'],condition_fingerprint=fingerprint,source_original_training_outcome='budget_exhausted',no_new_Train=True,scientific_verdict=None));evaluation.run(controls)
 out=b/'jobs'/name;closed_native(out);terminal=load(out/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8 and terminal['frozen_model_verified']
 for i in range(8):
  row=load(out/'native'/('trial-'+str(i)+'.json'));assert row['complete']and row['valid']and not row['censored']and len(row['samples'])==4001
 assert file_record(path)==before;full=dict(job,source_model_data=model);full['sha256']=sha(full);return model,full,out,terminal
try:
 _source_snapshot(actor,q['actor_commit']);assert RULE==q['rule'];producer=Path(q['producer']);start=time.monotonic()
 while True:
  guard();assert load(producer/'owner.json')==q['producer_owner'];alive=live(api,k,q['producer_owner'])
  if(producer/'exception.json').is_file():raise RuntimeError('native_conversion_failed_no_evaluation')
  if(producer/'terminal.json').is_file()and not alive:break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'native_conversion_wait_budget';wait_note('waiting_for_actual_native_conversion',exact_producer_owner=q['producer_owner'],producer_live=alive,native_evaluation_started=False);time.sleep(30)
 result=load(producer/'terminal.json');assert result['execution']=='completed'and result['validity']=='valid'and result['source_solo_revision']==q['source_DATA1_revision']and result['source_original_training_outcome']=='budget_exhausted'
 native=Path(result['native_conversion_terminal']['path']).parent;assert file_record(native/'terminal.json')==result['native_conversion_terminal'];closed_native(native)
 source=native/'native/model.json';record=file_record(source);model=load(source);physical=audit_physical_model_data(model,frozen=True);assert physical['effective_threshold']==100 and model['source_solo_revision']==q['source_DATA1_revision']
 from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import _closed_evaluation
 checked=_closed_evaluation(b/'controls'/q['baseline_job']);baseline=checked['model'];baseline_job=checked['job'];baseline_out=checked['output'];baseline_result=load(baseline_out/'terminal.json');assert baseline==model;write(c/'actual-baseline-reuse-audit.json',dict(source_controls=str(b/'controls'/q['baseline_job']),records=checked['records'],actual_job_digest_verified=True,baseline_native_not_repeated=True));proposal=propose_physical_same_matrix_threshold(baseline_out/'native',baseline_job,baseline);assert proposal['rule']==q['rule']and proposal['source_model_revision']==model['model_revision']and proposal['source_model_data_sha256']==model['sha256'];write(c/'threshold-proposal.json',proposal)
 if proposal['status']!='candidate':
  write(c/'terminal.json',dict(kind='timelearner_Classic_cap8_same_matrix_threshold_not_proposed',schema_version=1,execution='completed',proposal_status=proposal['status'],reason=proposal['reason'],baseline=baseline_result,source_original_training_outcome='budget_exhausted',native_candidate_or_classification_not_run=True,scientific_verdict=None));raise SystemExit(0)
 capacity();name=q['candidate_job'];plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=record,runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk'],python_source=q['actor'],controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,threshold=proposal['threshold']);write(c/'threshold-plan.json',plan);prepare_threshold(c/'threshold-plan.json');make_threshold(plan['controls']);candidate=Path(plan['output']);closed_native(candidate);t=load(candidate/'terminal.json');assert t['native_process_completed']and t['physical_roundtrip_verified']and t['explicit_threshold_candidate']
 path=candidate/'native/model.json';a=audit_physical_model_data(load(path),frozen=True);assert a['effective_threshold']==proposal['threshold'];_,_,out,actual=evaluate(path,q['confirmation_job']);assert actual['threshold']==proposal['threshold']and file_record(source)==record
 guard();_source_snapshot(actor,q['actor_commit']);counts=actual['counts'];write(c/'terminal.json',dict(kind='timelearner_Classic_cap8_actual_same_matrix_recognition_result',schema_version=1,execution='completed',validity='valid',actual_evaluation=actual,baseline_evaluation=baseline_result,proposal=file_record(c/'threshold-proposal.json'),source_DATA1_revision=q['source_DATA1_revision'],source_recognition_revision=model['model_revision'],source_original_training_outcome='budget_exhausted',source_unchanged=True,working_example_criterion_met=counts['TP']>=1 and counts['TN']>=2,protocol='historical_same_matrix',independent_evaluation=False,training_certificate_transferred=False,calibration_certificate_transferred=False,no_new_Train=True,full_primary_archival_pending=True,all_pattern_temporal_report_pending=True,scientific_verdict=None))
except SystemExit:raise
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_new_Train=True,scientific_verdict=None));raise
'''
 ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
 git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('add','request.json','worker.py','stimuli.json','parent-training-condition.json','training-condition-artifacts','.gitattributes','recovery.json','runtime-backend-location.json','backend-location-proof.json');git('commit','-qm','Resume cap8 from its audited complete native baseline without repeating it');git('bundle','create',str(c/'controls.bundle'),'--all')
 name='Classic-cap8-resume-backend-location-ej22';task='TimeLearner-'+name;command="& '"+sys.executable.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
 script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT24H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
 result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert result.returncode==0,result.stderr.decode(errors='replace')[-1000:]
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(result.stdout.decode('utf-8-sig')),parent_training_condition=q['parent_condition_fingerprint'],producer_owner=q['producer_owner'],phases=['reuse_verified_complete_baseline8','full_primary_threshold_proposal','one_native_threshold_candidate','actual_native_confirmation8'],same_matrix_diagnostic=True,no_new_Train=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
