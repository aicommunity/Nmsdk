from pathlib import Path
import ast,base64,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
load=lambda p:json.loads(p.read_bytes());api,k=_kernel()
predecessor=b/'controls/Classic-cap8-native-repeat-after-confirmation-ea13';owner=load(predecessor/'owner.json');assert owner['pid']==22564 and owner['creation_filetime']=='134400702405844120'
c=b/'controls/Classic-cap8-frozen-third-and-grid-after-repeat-ea19';assert not c.exists();c.mkdir()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
q=dict(kind='timelearner_Classic_cap8_predeclared_frozen_followups_queue',schema_version=1,actor=str(actor),actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',predecessor=str(predecessor),predecessor_owner=owner,predecessor_request=file_record(predecessor/'request.json'),preregistration_root_commit='c2cb0e54ac3eea5b1accf5a373b2848845a60700',third_run='classic-cap8-third-pulse-frozen-ea19',grid_run='classic-cap8-new-foil-grid-frozen-ea19',maximum_wait_seconds=65000,maximum_whole_seconds=80000,no_new_Train=True,no_threshold_selection=True,scientific_verdict=None);write(c/'request.json',q)
worker=r'''from pathlib import Path
from copy import deepcopy
import ctypes as C,datetime,json,math,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _source
from Scripts.StructTrain.TimeLearner import prepared_physical_study as study
from Scripts.StructTrain.TimeLearner import prepared_physical_evaluation as evaluation
from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import _closed_evaluation
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
api,k=_kernel();begin=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));records={n:file_record(c/n)for n in ['worker.py','request.json']}
def guard():
 assert time.monotonic()-begin<q['maximum_whole_seconds'],'frozen_followups_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v
 assert file_record(Path(q['predecessor_request']['path']))==q['predecessor_request']
def capacity():
 m=api.Memory();m.length=C.sizeof(m);api.check(api.memory_status(C.byref(m)));assert m.available_physical>=10*1024**3 and shutil.disk_usage(b).free>=3*1024**3,'frozen_followup_capacity'
def condition(job,model,runtime,design,index=None):
 trials=job['trials']if index is None else [job['trials'][index]]
 fields=('label','pattern_isi','pattern_hash','duration','reset_policy','record_threshold_potential')
 presentation=design if index is None else dict(protocol_id=design['protocol_id'],reset_policy='reset_per_trial',time_frame='relative_to_actual_first_input')
 payloads=dict(algorithm=dict(operation='physical-model-evaluate',implementation_id=job['implementation_id'],native_runtime_content=runtime_content_identity(runtime)),model_spec=model['configuration']['model'],storage_profiles=dict(effective_graph_sha256=model['model_revision'],neuron_class=model['configuration']['model']['neuron_class']),initial_state=dict(frozen_recognition_graph=model['model_revision'],dynamic_checkpoint=False),training_plan=dict(performed=False),input_data=dict(trials=[{k:t[k]for k in fields}for t in trials]),presentation_protocol=presentation,calibration_spec=dict(performed=False,fixed_threshold=model['threshold'],selected_on_previous_eight_pattern_matrix=True),evaluation_spec=dict(criterion=job['criterion'],coverage_policy=job['coverage_policy'],new_positive_class_assessed=False),execution_policy=dict(maximum_model_ticks=sum(math.ceil(t['duration']*2000)+4 for t in trials),native_memory_bytes=8*1024**3,native_wall_seconds=3600),randomness_spec=dict(random_factors=[],independent_stochastic_repetitions=False))
 objects={k:artifact(k,v)for k,v in payloads.items()};spec=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256']for k,v in objects.items()});assert ConditionSpec.loads(spec.dumps())==spec
 return dict(condition=spec.to_object(),condition_fingerprint=spec.fingerprint,artifacts={v['sha256']:v for v in objects.values()},descriptor_integrity_only=True,scientific_verdict=None)
try:
 _source_snapshot(actor,q['actor_commit']);previous=Path(q['predecessor']);start=time.monotonic()
 while True:
  guard();assert load(previous/'owner.json')==q['predecessor_owner'];alive=live(api,k,q['predecessor_owner'])
  if(previous/'exception.json').is_file():raise RuntimeError('native_repeat_failed_no_frozen_followups')
  if(previous/'terminal.json').is_file()and not alive:break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'frozen_followups_predecessor_wait_budget';p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_owner_live=alive,exact_predecessor=q['predecessor_owner'],native_followups_started=False))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 prior=load(previous/'terminal.json');assert prior['execution']=='completed'and prior['validity']=='valid'and prior['all_eight_actual_responses_compared']and prior['frozen_study_adapter_admitted']
 if prior['source_no_threshold_candidate']:
  write(c/'terminal.json',dict(execution='completed',validity='valid',no_threshold_candidate=True,frozen_classification_followups_not_run=True,source_negative_result_retained=True,no_new_Train=True,no_threshold_selection=True,scientific_verdict=None))
 else:
  repeat_request=load(Path(q['predecessor_request']['path']));source_controls=b/'controls'/repeat_request['run_id'];source=_source(source_controls);model=source['model'];before=file_record(source['model_path']);original=source['job'];target=next(t for t in original['trials']if t['label']=='target');assert model['configuration']['model']['frequency_hz']==2000 and [round(x*2000)for x in target['pattern_isi']]==[20,160,320,480]
  name=q['third_run'];job=deepcopy(original);job.pop('sha256');job.pop('source_model_data');job['run_id']=name;job['trials']=[];ticks=[240,320,400,480,560,640,720,800]
  for tick in ticks:
   pattern=[.01,.08,(tick-160)/2000,(960-tick)/2000];control=tick==480;assert (pattern==target['pattern_isi'])==control
   job['trials'].append(dict(target,run_id=name,trial_id=name+'/tick-'+str(tick),sample_id=target['sample_id']if control else'classic-cap8-third-pulse-tick-'+str(tick),label='target'if control else'foil',pattern_isi=pattern,pattern_hash=sha(pattern),duration=2,reset_policy='reset_per_trial',record_threshold_potential=True))
  job['maximum_model_ticks']=sum(math.ceil(t['duration']*2000)+4 for t in job['trials']);full=dict(job,source_model_data=model);full['sha256']=sha(full);validate_job('physical-model-evaluate',full,(model,))
  design=dict(protocol_id='fixed_first_second_last_varied_third_v1',pulse_count=4,first_input_delay_ticks=20,second_from_first_ticks=160,last_from_first_ticks=960,third_from_first_ticks=ticks,target_third_from_first_ticks=480,observation_ticks=4000,reset_policy='reset_per_trial',selection_scope='posthoc_mechanism_diagnostic; not_independent_holdout',training_performed=False,calibration_performed=False,scientific_verdict=None)
  identity=condition(job,model,source['runtime'],design);identity['condition_scope']='matrix';identity['case_conditions']={t['sample_id']:condition(job,model,source['runtime'],design,i)for i,t in enumerate(job['trials'])};write(c/'third-design.json',design);write(c/'third-condition.json',identity)
  from Scripts.StructTrain.TimeLearner.runtime import file_record
  plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=name,source_data=before,runtime_manifest=file_record(source_controls/'runtime.json'),sdk_source=source['spec']['sdk_source'],worker_origin=dict(root_commit=q['actor_commit'],path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job)
  planpath=c/'third-plan.json';write(planpath,plan);capacity();third=evaluation.prepare(planpath);write(c/'third-starting.json',dict(controls=str(third),condition_fingerprint=identity['condition_fingerprint'],preregistration_root_commit=q['preregistration_root_commit'],model=before));evaluation.run(third);actual=_closed_evaluation(third)
  oi=next(i for i,t in enumerate(original['trials'])if t['label']=='target');ni=next(i for i,t in enumerate(job['trials'])if t['label']=='target')
  with trial_response_comparison(model,physical_data=True)as compare:comparison=compare(load(source['output']/'native'/('trial-'+str(oi)+'.json')),load(actual['output']/'native'/('trial-'+str(ni)+'.json')))
  assert comparison['response_preserved']and file_record(source['model_path'])==before;write(c/'third-target-comparison.json',comparison)
  observed=[load(actual['output']/'native'/('trial-'+str(i)+'.json'))for i in range(8)];timing=summarize_trial_timing(full,observed,actual['metrics']);write(c/'third-timing.json',timing);third_result=dict(execution='completed',validity='valid',counts=actual['metrics']['pooled_counts'],complete_observations=8,threshold=model['threshold'],model_revision=model['model_revision'],target_control_preserved=True,source_training_outcome='budget_exhausted',training_performed=False,calibration_performed=False,independent_holdout=False,scientific_verdict=None);write(c/'third-completed.json',third_result);guard()
  capacity();grid=b/'controls'/q['grid_run'];assert not grid.exists();grid.mkdir();declaration=dict(kind='timelearner_physical_study_preparation',schema_version=1,source_controls=str(source_controls),destination=str(grid),inputs=str(b/'jobs'/(q['grid_run']+'-inputs')),output=str(b/'jobs'/q['grid_run']),run_id=q['grid_run'],study=dict(protocol='new_foils'),python_source=str(actor),python_root=q['actor_commit']);write(c/'grid-declaration.json',declaration);prepared=study.prepare(declaration);write(c/'grid-prepared.json',prepared);study.run(grid);grid_result=load(b/'jobs'/q['grid_run']/'terminal.json');assert grid_result['execution']=='completed'and grid_result['validity']=='valid'and grid_result['frozen_model_verified']and file_record(source['model_path'])==before;guard();_source_snapshot(actor,q['actor_commit'])
  write(c/'terminal.json',dict(kind='timelearner_Classic_cap8_frozen_third_and_new_foils',schema_version=1,execution='completed',validity='valid',third=third_result,new_foils=grid_result,model_revision=model['model_revision'],threshold=model['threshold'],new_Train=False,new_threshold_selected=False,full_primary_and_all_pattern_figures_pending=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_new_Train=True,scientific_verdict=None));raise
'''
ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
git('init','-q');git('add','request.json','worker.py','.gitattributes');git('commit','-qm','Queue predeclared cap8 frozen third-pulse and new-foil controls after exact physical repeat');git('bundle','create',str(c/'controls.bundle'),'--all')
task='TimeLearner-Classic-cap8-frozen-followups-ea19';command="& '"+sys.executable.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT24H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr.decode(errors='replace')[-1000:];print(json.dumps(dict(dispatched=True,job=c.name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(r.stdout.decode('utf-8-sig')),actor_root=q['actor_commit'],preregistration_root_commit=q['preregistration_root_commit'],exact_predecessor_owner=owner,actual_native_followups_not_yet_started=True,no_new_Train=True,no_new_threshold_selection=True,scientific_verdict=None)))
