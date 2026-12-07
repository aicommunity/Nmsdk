from pathlib import Path
import ast,base64,importlib.util,json,subprocess,sys,traceback
def main():
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 _source_snapshot(actor,'177cc36df02caf33af859852bc7ef4e14fb7ddea')
 observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
 p=b/'controls/Classic-cap8-physical-projection-dz13';assert(p/'owner.json').is_file()
 native=b/'jobs/classic-n0-length4-cap24-dp17/train/process/owned-process.json';v=json.loads(native.read_bytes());assert v['pid']==14884 and v['creation_filetime']=='134400627192273692'
 name='Classic-cap8-native-conversion-after-cap24-dz21';c=b/'controls'/name;assert not c.exists();c.mkdir()
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 q=dict(kind='timelearner_audited_Classic_cap8_native_conversion_queue',schema_version=1,actor=str(actor),actor_commit='177cc36df02caf33af859852bc7ef4e14fb7ddea',sdk=str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'),sdk_commit='891a75b39b2b020025aedc7e6158f89fd2f25ed2',projection_control=str(p),projection_owner=json.loads((p/'owner.json').read_bytes()),projection_output=str(b/'jobs'/p.name),predecessor_native_owner=v,predecessor_job=str(b/'jobs/classic-n0-length4-cap24-dp17'),observer=str(observer),observer_sha256=file_record(observer)['sha256'],native_runtime=file_record(b/'controls/classic-n0-length4-cap8-dp17/runtime.json'),cap8_full_primary_audit=file_record(b/'controls/cap8-readonly-audit16-dx11/original-case/full-primary-audit.json'),conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[],model_revision='b82b884e18fb1871a1db8d6925586c2e50946cb073598d7726b8bcf79c938e56',protocol_root_commit='55e33c56479e32e4a8beeec6cf3de05384b7f83b',conversion_job='classic-cap8-native-recognition-conversion-dz21',maximum_wait_seconds=50000,no_native_Train=True,classification_not_yet_performed=True,scientific_verdict=None)
 write(c/'request.json',q)
 worker=r'''from pathlib import Path
import ctypes as C,datetime,importlib.util,json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_evidence import load
observer=Path(q['observer']);assert file_record(observer)['sha256']==q['observer_sha256'];n='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(n,observer);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));records={n:file_record(c/n)for n in ['worker.py','request.json']};begun=time.monotonic()
def guard():
 assert time.monotonic()-begun<q['maximum_wait_seconds'],'native_conversion_queue_budget'
 for n,v in records.items():assert file_record(c/n)==v,'native_conversion_controls_changed'
 assert file_record(Path(q['native_runtime']['path']))==q['native_runtime']and file_record(Path(q['cap8_full_primary_audit']['path']))==q['cap8_full_primary_audit']
try:
 _source_snapshot(actor,q['actor_commit']);projection=Path(q['projection_control']);out=Path(q['projection_output']);predecessor=Path(q['predecessor_job'])
 while True:
  guard();assert load(projection/'owner.json')==q['projection_owner'];projection_live=live(api,k,q['projection_owner']);previous_live=live(api,k,q['predecessor_native_owner'])
  if(projection/'exception.json').exists():raise RuntimeError('source_physical_projection_failed_no_native_conversion')
  memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
  if not projection_live and not previous_live and memory.available_physical>=12*1024**3 and shutil.disk_usage(b).free>=2*1024**3:break
  p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),projection_owner_live=projection_live,cap24_native_owner_live=previous_live,available_physical_bytes=memory.available_physical,no_native_job_started=True))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 assert load(projection/'terminal.json')['physical_projection_complete']and load(projection/'process-result.json')['all_processes_closed']
 assert all(not live(api,k,load(p))for p in(projection/'process').rglob('owned-process.json'))
 assert load(predecessor/'train/process/owned-process.json')==q['predecessor_native_owner']
 for phase in ['preflight','factor-preflight','train']:
  assert load(predecessor/phase/'process/result.json')['all_processes_closed']and all(not live(api,k,load(p))for p in(predecessor/phase/'process').rglob('owned-process.json'))
 source=out/'physical-model-DATA.json';proof=load(out/'physical-projection.json');assert file_record(source)==proof['output']and proof['model_revision']==q['model_revision']and proof['training_certificate_transferred']is False
 audit=load(Path(q['cap8_full_primary_audit']['path']));assert audit['training_outcome']=='budget_exhausted'and not audit['completed_boundary']and audit['full_primary_audit']['training_audit']['model_revision']==q['model_revision']
 name=q['conversion_job'];dest=b/'controls'/name;inputs=b/'jobs'/(name+'-inputs');result=b/'jobs'/name
 plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=file_record(source),runtime_manifest=q['native_runtime'],sdk_source=q['sdk'],python_source=q['actor'],controls=str(dest),inputs=str(inputs),output=str(result),job_id=name,conversion_spec=q['conversion_spec'],reference_amplitudes=q['reference_amplitudes']);write(c/'conversion-plan.json',plan)
 guard();_source_snapshot(actor,q['actor_commit']);prepare_conversion(c/'conversion-plan.json');write(c/'native-conversion-starting.json',dict(source_model_revision=q['model_revision'],conversion_spec=q['conversion_spec'],physical_projection_closed=True,predecessor_native_closed=True,protocol_root_commit=q['protocol_root_commit'],no_Train=True,scientific_verdict=None));run(dest)
 terminal=load(result/'terminal.json');assert terminal['native_process_completed']and terminal['physical_roundtrip_verified']and terminal['explicit_conversion']and terminal['training_certificate_transferred']is False and terminal['calibration_confirmed']is False
 write(c/'terminal.json',dict(execution='completed',validity='valid',native_conversion_terminal=file_record(result/'terminal.json'),model_revision=terminal['model_revision'],source_solo_revision=q['model_revision'],source_original_training_outcome='budget_exhausted',source_original_unchanged=True,calibration_or_classification_performed=False,no_native_Train=True,next_step='declared_nonspiking_baseline_then_one_same_matrix_threshold_and_real_evaluation',scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_native_Train=True,scientific_verdict=None));raise
'''
 ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
 git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('add','request.json','worker.py','.gitattributes');git('commit','-qm','Queue native physical import and identity recognition conversion of audited cap8 after existing Train24 closes');git('bundle','create',str(c/'controls.bundle'),'--all')
 exe=json.loads(Path(q['native_runtime']['path']).read_bytes())['executable']['path'];python=sys.executable;task='TimeLearner-'+name;command="& '"+python.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
 script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT18H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
 result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert result.returncode==0,result.stderr.decode(errors='replace')[-1000:]
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(result.stdout.decode('utf-8-sig')),predecessor_native_owner=v,waits_without_changing_live_Train24=True,protocol_root_commit=q['protocol_root_commit'],no_native_Train=True,scientific_verdict=None)))
try:main()
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
