from pathlib import Path
import ast,base64,json,shutil,subprocess,sys,traceback
def main():
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,validate_artifact
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
 load=lambda p:json.loads(p.read_bytes());producer=b/'controls/Classic-cap24-primary-DATA-and-conversion-after-cap8-ec3';owner=load(producer/'owner.json');assert owner['pid']==14440 and owner['creation_filetime']=='134400731008902234'
 original=b/'controls/Classic-candidate-cap-pair-dp17';parent=load(original/'conditions.json')['cases']['24'];condition=ConditionSpec.loads(json.dumps(parent['condition']));assert condition.fingerprint==parent['fingerprint']=='2792ed60890930bb0e46ca418cd62beeb81e442381b97c8c93a2bcc73960c01d'
 pattern_source=b/'controls/classic-policy4-recognition-baseline-dj10/request.json';prior=load(pattern_source);patterns=[{k:v[k]for k in ['sample_id','label','pattern_hash','pattern_isi','duration','maximum_samples','reset_policy','record_threshold_potential']}for v in prior['job']['trials']]
 assert len(patterns)==8 and len({v['sample_id']for v in patterns})==8 and len({v['pattern_hash']for v in patterns})==8 and sum(v['label']=='target'for v in patterns)==1
 assert next(v['pattern_isi']for v in patterns if v['label']=='target')==[.01,.08,.16,.24]
 for row in patterns:assert row['pattern_hash']==sha(row['pattern_isi'])and row['duration']==2 and row['maximum_samples']==4005 and row['reset_policy']=='reset_per_trial'and row['record_threshold_potential']is True
 name='Classic-cap24-baseline-midgap-confirmation-ec5';c=b/'controls'/name;assert not c.exists();c.mkdir();(c/'training-condition-artifacts').mkdir()
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 copied={}
 for role,row in parent['artifacts'].items():
  record=row['file'];assert type(record)is dict and file_record(Path(record['path']))==record
  value=load(Path(record['path']));validate_artifact(value,role,getattr(condition,role));dest=c/'training-condition-artifacts'/(role+'.json');shutil.copyfile(record['path'],dest);copied[role]=file_record(dest)
 condition.resolve({load(Path(r['path']))['sha256']:load(Path(r['path']))for r in copied.values()});write(c/'parent-training-condition.json',condition.to_object());write(c/'stimuli.json',dict(patterns=patterns,criterion=prior['job']['criterion'],source=file_record(pattern_source),source_used_only_for_stimuli=True,source_model_or_responses_not_imported=True))
 q=dict(kind='timelearner_Classic_cap24_same_matrix_recognition_sequence',schema_version=1,actor=str(actor),actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',sdk=str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'),sdk_commit='891a75b39b2b020025aedc7e6158f89fd2f25ed2',producer=str(producer),producer_owner=owner,producer_request=file_record(producer/'request.json'),source_DATA1_revision=None,source_original_training_outcome=None,source_completed_boundary=None,original_case_job_sha256='632aa8a3f1823351e94dab93a3b6c1dbd4042079c4d5ba2a3601b87fde5b3713',runtime_manifest=file_record(b/'controls/classic-n0-length4-cap24-dp17/runtime.json'),parent_condition_fingerprint=condition.fingerprint,parent_artifacts=copied,protocol_root_commit='10a803116a307aef5316dbc4cbb80f8b73051362',baseline_job='classic-cap24-data2-baseline8-ec5',candidate_job='classic-cap24-data3-midgap-ec5',confirmation_job='classic-cap24-data3-confirmation8-ec5',rule='midpoint_of_target_maximum_and_highest_strictly_lower_foil_maximum',protocol='historical_same_matrix',independent_evaluation=False,no_new_Train=True,maximum_wait_seconds=100000,maximum_whole_seconds=136800,scientific_verdict=None)
 write(c/'request.json',q)
 worker=r'''from pathlib import Path
import copy,ctypes as C,datetime,json,os,shutil,sys,time,traceback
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
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();begun=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
records={n:file_record(c/n)for n in ['worker.py','request.json','stimuli.json','parent-training-condition.json']};records.update({str(Path(v['path']).relative_to(c)):v for v in q['parent_artifacts'].values()})
def guard():
 assert time.monotonic()-begun<q['maximum_whole_seconds'],'recognition_sequence_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v,'recognition_controls_changed'
 for n in ['runtime_manifest','producer_request']+(['source_full_audit']if 'source_full_audit'in q else[]):assert file_record(Path(q[n]['path']))==q[n],'recognition_source_binding_changed'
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
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=name,source_data=before,runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk'],worker_origin=dict(root_commit=q['actor_commit'],path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job);p=c/(name+'-plan.json');write(p,plan);controls=evaluation.prepare(p);write(c/(name+'-starting.json'),dict(controls=str(controls),model_revision=model['model_revision'],condition_fingerprint=fingerprint,source_original_training_outcome=q['source_original_training_outcome'],source_completed_boundary=q['source_completed_boundary'],no_new_Train=True,scientific_verdict=None));evaluation.run(controls)
 out=b/'jobs'/name;closed_native(out);terminal=load(out/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8 and terminal['frozen_model_verified']
 for i in range(8):
  row=load(out/'native'/('trial-'+str(i)+'.json'));assert row['complete']and row['valid']and not row['censored']and len(row['samples'])==4001
 assert file_record(path)==before;return model,dict(job,source_model_data=model),out,terminal
try:
 _source_snapshot(actor,q['actor_commit']);assert RULE==q['rule'];producer=Path(q['producer']);start=time.monotonic()
 while True:
  guard();assert load(producer/'owner.json')==q['producer_owner'];alive=live(api,k,q['producer_owner'])
  if(producer/'exception.json').is_file():raise RuntimeError('native_conversion_failed_no_evaluation')
  if(producer/'terminal.json').is_file()and not alive:break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'native_conversion_wait_budget';wait_note('waiting_for_actual_native_conversion',exact_producer_owner=q['producer_owner'],producer_live=alive,native_evaluation_started=False);time.sleep(30)
 result=load(producer/'terminal.json');assert result['execution']=='completed'and result['validity']=='valid';binding=load(Path(result['actual_source_binding']['path']));assert file_record(Path(result['actual_source_binding']['path']))==result['actual_source_binding']and binding['job_sha256']==q['original_case_job_sha256'];q['source_full_audit']=result['source_full_audit'];assert file_record(Path(q['source_full_audit']['path']))==q['source_full_audit'];audit=load(Path(q['source_full_audit']['path']));assert audit['job_sha256']==q['original_case_job_sha256']and audit['source_execution']==binding['source_execution']and audit['full_primary_audit']['training_audit']['model_revision']==binding['model_revision']==result['source_solo_revision']and audit['training_outcome']==binding['training_outcome']==result['source_original_training_outcome']and audit['completed_boundary']==binding['completed_boundary']==result['source_completed_boundary'];q['source_DATA1_revision']=result['source_solo_revision'];q['source_original_training_outcome']=result['source_original_training_outcome'];q['source_completed_boundary']=result['source_completed_boundary'];write(c/'actual-source-bound-before-first-evaluation.json',dict(producer_terminal=file_record(producer/'terminal.json'),source_binding=result['actual_source_binding'],full_primary_audit=q['source_full_audit'],actual_model_revision=q['source_DATA1_revision'],actual_training_outcome=q['source_original_training_outcome'],completed_boundary=q['source_completed_boundary'],native_evaluation_not_yet_started=True,scientific_verdict=None))
 native=Path(result['native_conversion_terminal']['path']).parent;assert file_record(native/'terminal.json')==result['native_conversion_terminal'];closed_native(native)
 source=native/'native/model.json';record=file_record(source);model=load(source);physical=audit_physical_model_data(model,frozen=True);assert physical['effective_threshold']==100 and model['source_solo_revision']==q['source_DATA1_revision']
 baseline,baseline_job,baseline_out,baseline_result=evaluate(source,q['baseline_job']);proposal=propose_physical_same_matrix_threshold(baseline_out/'native',baseline_job,baseline);assert proposal['rule']==q['rule']and proposal['source_model_revision']==model['model_revision']and proposal['source_model_data_sha256']==model['sha256'];write(c/'threshold-proposal.json',proposal)
 if proposal['status']!='candidate':
  write(c/'terminal.json',dict(kind='timelearner_Classic_cap24_same_matrix_threshold_not_proposed',schema_version=1,execution='completed',proposal_status=proposal['status'],reason=proposal['reason'],baseline=baseline_result,source_original_training_outcome=q['source_original_training_outcome'],source_completed_boundary=q['source_completed_boundary'],native_candidate_or_classification_not_run=True,scientific_verdict=None));raise SystemExit(0)
 capacity();name=q['candidate_job'];plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=record,runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk'],python_source=q['actor'],controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,threshold=proposal['threshold']);write(c/'threshold-plan.json',plan);prepare_threshold(c/'threshold-plan.json');make_threshold(plan['controls']);candidate=Path(plan['output']);closed_native(candidate);t=load(candidate/'terminal.json');assert t['native_process_completed']and t['physical_roundtrip_verified']and t['explicit_threshold_candidate']
 path=candidate/'native/model.json';a=audit_physical_model_data(load(path),frozen=True);assert a['effective_threshold']==proposal['threshold'];_,_,out,actual=evaluate(path,q['confirmation_job']);assert actual['threshold']==proposal['threshold']and file_record(source)==record
 guard();_source_snapshot(actor,q['actor_commit']);counts=actual['counts'];write(c/'terminal.json',dict(kind='timelearner_Classic_cap24_actual_same_matrix_recognition_result',schema_version=1,execution='completed',validity='valid',actual_evaluation=actual,baseline_evaluation=baseline_result,proposal=file_record(c/'threshold-proposal.json'),source_DATA1_revision=q['source_DATA1_revision'],source_recognition_revision=model['model_revision'],source_original_training_outcome=q['source_original_training_outcome'],source_completed_boundary=q['source_completed_boundary'],source_unchanged=True,working_example_criterion_met=counts['TP']>=1 and counts['TN']>=2,protocol='historical_same_matrix',independent_evaluation=False,training_certificate_transferred=False,calibration_certificate_transferred=False,no_new_Train=True,full_primary_archival_pending=True,all_pattern_temporal_report_pending=True,scientific_verdict=None))
except SystemExit:raise
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_new_Train=True,scientific_verdict=None));raise
'''
 ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
 git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('add','request.json','worker.py','stimuli.json','parent-training-condition.json','training-condition-artifacts','.gitattributes');git('commit','-qm','Queue declared cap24 frozen baseline, one same-matrix threshold and real confirmation after actual native conversion');git('bundle','create',str(c/'controls.bundle'),'--all')
 task='TimeLearner-'+name;command="& '"+sys.executable.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
 script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT48H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
 result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert result.returncode==0,result.stderr.decode(errors='replace')[-1000:]
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(result.stdout.decode('utf-8-sig')),parent_training_condition=condition.fingerprint,producer_owner=owner,phases=['native_nonspiking_baseline8','full_primary_threshold_proposal','one_native_threshold_candidate','actual_native_confirmation8'],same_matrix_diagnostic=True,no_new_Train=True,scientific_verdict=None)))
try:main()
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
