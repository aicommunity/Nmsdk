from pathlib import Path
import ast,base64,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
load=lambda p:json.loads(p.read_bytes());api,k=_kernel();tests=b/'controls/physical-repeat-actual-source-metadata-tests-ea10';result=load(tests/'test-result.json');assert result['testsRun']==6 and result['successful']and not result['skipped']and not live(api,k,load(tests/'owner.json'))and load(tests/'process-result.json')['all_processes_closed']
predecessor=b/'controls/Classic-cap24-baseline-midgap-confirmation-ec5';owner=load(predecessor/'owner.json');assert owner['pid']==12580 and owner['creation_filetime']=='134400732660704183'
c=b/'controls/Classic-cap24-native-repeat-after-confirmation-ec11';assert not c.exists();c.mkdir()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
q=dict(kind='timelearner_Classic_cap24_native_physical_repeat_queue',schema_version=1,actor=str(actor),actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',predecessor=str(predecessor),predecessor_owner=owner,predecessor_request=file_record(predecessor/'request.json'),accepted_tests=file_record(tests/'test-result.json'),accepted_tests_terminal=file_record(tests/'terminal.json'),run_id='classic-cap24-fresh-physical-repeat-ec11',maximum_wait_seconds=100000,maximum_whole_seconds=136800,no_new_Train=True,no_threshold_selection=True,scientific_verdict=None);write(c/'request.json',q)
worker=r'''from pathlib import Path
import ctypes as C,datetime,json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import prepare,run
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _source
api,k=_kernel();begin=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));records={n:file_record(c/n)for n in ['worker.py','request.json']}
def guard():
 assert time.monotonic()-begin<q['maximum_whole_seconds'],'native_repeat_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v
 for n in ['predecessor_request','accepted_tests','accepted_tests_terminal']:assert file_record(Path(q[n]['path']))==q[n]
try:
 _source_snapshot(actor,q['actor_commit']);previous=Path(q['predecessor']);start=time.monotonic()
 while True:
  guard();assert load(previous/'owner.json')==q['predecessor_owner'];alive=live(api,k,q['predecessor_owner'])
  if(previous/'exception.json').is_file():raise RuntimeError('source_recognition_sequence_failed_no_repeat')
  if(previous/'terminal.json').is_file()and not alive:break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'native_repeat_predecessor_wait_budget';p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_owner_live=alive,exact_predecessor=q['predecessor_owner'],native_repeat_started=False))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 terminal=load(previous/'terminal.json');source_outcome=terminal['source_original_training_outcome'];source_boundary=terminal['source_completed_boundary'];request=load(Path(q['predecessor_request']['path']));negative=terminal.get('native_candidate_or_classification_not_run')is True
 source_name=request['baseline_job']if negative else request['confirmation_job'];source=b/'controls'/source_name
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>=10*1024**3 and shutil.disk_usage(b).free>=3*1024**3,'native_repeat_capacity'
 declaration=dict(kind='timelearner_physical_repeat_preparation',schema_version=1,source_controls=str(source),run_id=q['run_id'],python_source=q['actor'],python_root=q['actor_commit']);write(c/'repeat-declaration.json',declaration);prepared=prepare(declaration);write(c/'repeat-starting.json',dict(controls=str(prepared),original_calibration_had_no_candidate=negative,source_training_outcome=source_outcome,source_completed_boundary=source_boundary,new_Train=False,threshold_selected=False,scientific_verdict=None));result=run(prepared);verified=_source(prepared);assert result['all_eight_waveforms_and_events_preserved']and verified['model']['model_revision']==result['model_revision']and verified['metrics']['pooled_counts']==result['counts'];guard();_source_snapshot(actor,q['actor_commit'])
 write(c/'terminal.json',dict(kind='timelearner_Classic_cap24_full_native_repeat_and_study_admission',schema_version=1,execution='completed',validity='valid',actual_repeat=result,repeat_terminal=file_record(b/'jobs'/q['run_id']/'repeat-terminal.json'),frozen_study_adapter_admitted=True,all_eight_actual_responses_compared=True,source_original_training_outcome=source_outcome,source_completed_boundary=source_boundary,source_no_threshold_candidate=negative,new_Train=False,new_threshold_selected=False,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_new_Train=True,scientific_verdict=None));raise
'''
ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
git('init','-q');git('add','request.json','worker.py','.gitattributes');git('commit','-qm','Queue full native DATA repeat and verified study admission after cap24 recognition without changing any stimulus or threshold');git('bundle','create',str(c/'controls.bundle'),'--all')
task='TimeLearner-Classic-cap24-native-repeat-ec11';command="& '"+sys.executable.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT48H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr.decode(errors='replace')[-1000:];print(json.dumps(dict(dispatched=True,job=c.name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(r.stdout.decode('utf-8-sig')),actor_root=q['actor_commit'],accepted_metadata_tests=6,exact_predecessor_owner=owner,actual_native_repeat_not_yet_started=True,no_new_Train=True,no_new_threshold_selection=True,scientific_verdict=None)))
