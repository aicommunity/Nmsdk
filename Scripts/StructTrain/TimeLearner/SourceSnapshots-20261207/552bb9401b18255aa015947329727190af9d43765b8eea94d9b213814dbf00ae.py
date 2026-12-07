from pathlib import Path
import ast,base64,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
load=lambda p:json.loads(p.read_bytes());previous=b/'controls/Classic-cap24-after-cap8-audit-dx29';cap8=b/'controls/Classic-cap8-frozen-third-and-grid-after-repeat-ea19';owner=load(previous/'owner.json');other=load(cap8/'owner.json');assert owner['pid']==14936 and owner['creation_filetime']=='134400625073052967'and other['pid']==22716 and other['creation_filetime']=='134400711894710814'
case=b/'controls/classic-n0-length4-cap24-dp17';assert load(case/'job.json')['sha256']=='632aa8a3f1823351e94dab93a3b6c1dbd4042079c4d5ba2a3601b87fde5b3713'
c=b/'controls/Classic-cap24-primary-DATA-and-conversion-after-cap8-ec3';assert not c.exists();c.mkdir()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
q=dict(kind='timelearner_cap24_actual_primary_projection_conversion_queue',schema_version=1,actor=str(actor),actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',sdk=str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'),sdk_commit='891a75b39b2b020025aedc7e6158f89fd2f25ed2',training_control=str(previous),training_owner=owner,training_request=file_record(previous/'request.json'),original_case=str(case),job_sha256=load(case/'job.json')['sha256'],job_record=file_record(case/'job.json'),runtime_manifest=file_record(case/'runtime.json'),cap8_control=str(cap8),cap8_owner=other,cap8_request=file_record(cap8/'request.json'),protocol_root_commit='10a803116a307aef5316dbc4cbb80f8b73051362',maximum_wait_seconds=100000,maximum_whole_seconds=133200,projection_output=str(b/'jobs/Classic-cap24-primary-and-physical-DATA-ec3'),conversion_job='classic-cap24-native-recognition-conversion-ec3',conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[],no_Train_restart=True,scientific_verdict=None);write(c/'request.json',q)
worker=r'''from pathlib import Path
import ctypes as C,datetime,json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run as convert
api,k=_kernel();begin=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));records={n:file_record(c/n)for n in ['worker.py','request.json','project-and-pack.py']}
def guard():
 assert time.monotonic()-begin<q['maximum_whole_seconds'],'cap24_posttraining_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v,'cap24_posttraining_controls_changed'
 for n in ['training_request','job_record','runtime_manifest','cap8_request']:assert file_record(Path(q[n]['path']))==q[n],'cap24_posttraining_source_changed'
def all_owned_closed(directory):
 return all(not live(api,k,load(p))for p in directory.rglob('owned-process.json'))
def capacity(minimum):
 m=api.Memory();m.length=C.sizeof(m);api.check(api.memory_status(C.byref(m)));return m.available_physical>=minimum and shutil.disk_usage(b).free>=8*1024**3
try:
 _source_snapshot(actor,q['actor_commit']);training=Path(q['training_control']);other=Path(q['cap8_control']);start=time.monotonic()
 while True:
  guard();assert load(training/'owner.json')==q['training_owner']and load(other/'owner.json')==q['cap8_owner'];alive=live(api,k,q['training_owner']);other_alive=live(api,k,q['cap8_owner'])
  if(training/'exception.json').is_file():raise RuntimeError('original_cap24_Train_or_full_audit_failed_preserved_no_retry')
  if(other/'exception.json').is_file():raise RuntimeError('cap8_followup_technical_failure_requires_review_no_cap24_native_retry')
  if not alive and not other_alive and (training/'terminal.json').is_file()and(other/'terminal.json').is_file()and capacity(18*1024**3):break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'cap24_posttraining_predecessor_wait_budget';p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cap24_exact_owner_live=alive,cap8_frozen_followup_exact_owner_live=other_alive,projection_or_native_conversion_started=False))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 terminal=load(training/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid';audit_record=terminal['case24_full_primary_audit'];assert file_record(Path(audit_record['path']))==audit_record
 proof=load(Path(audit_record['path']));assert proof['job_sha256']==q['job_sha256']and proof['process_closed']and proof['original_outcome_unchanged'];case=Path(q['original_case']);case_spec=load(case/'specification.json');job_out=Path(case_spec['output']);assert job_out==b/'jobs/classic-n0-length4-cap24-dp17'
 assert all_owned_closed(job_out)and all_owned_closed(training)
 for root in [*list((b/'jobs').glob('*cap8*')),*list((b/'controls').glob('*cap8*'))]:assert all_owned_closed(root),'cap8_owned_child_still_live'
 for phase in ['preflight','factor-preflight','train']:
  result=load(job_out/phase/'process-result.json');assert result['execution']=='completed'and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured'
 audit_process=load(training/'audit-process-result.json');assert audit_process['execution']=='completed'and audit_process['all_processes_closed']and audit_process['runtime_provenance']=='loaded_files_captured'
 execution=load(job_out/'train/native/execution.json');assert file_record(job_out/'train/native/execution.json')==proof['source_execution']and execution['job_sha256']==q['job_sha256']and execution['training_outcome']==proof['training_outcome']==terminal['training_outcome']and execution['completed_boundary']==proof['completed_boundary']==terminal['completed_boundary']
 filename=execution['package_path'];assert type(filename)is str and Path(filename).name==filename and '/'not in filename and '\\'not in filename and ':'not in filename
 package=job_out/'train/native'/filename;package_record=file_record(package);revision=execution['model_revision'];assert proof['full_primary_audit']['training_audit']['model_revision']==revision
 destination=Path(q['projection_output']);assert not destination.exists();destination.mkdir();binding=dict(kind='timelearner_cap24_actual_completed_training_source_binding',schema_version=1,job_sha256=q['job_sha256'],model_revision=revision,training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],source_package=package_record,full_audit=audit_record,source_execution=proof['source_execution'],original_case=str(case),original_job_output=str(job_out),original_audit_control=str(training),original_pair_controls=str(b/'controls/Classic-candidate-cap-pair-dp17'),native_runtime=q['runtime_manifest'],protocol_root_commit=q['protocol_root_commit'],scientific_verdict=None);write(c/'actual-source-binding.json',binding)
 runtime=load(Path(q['runtime_manifest']['path']));backend=file_record(actor/'Scripts/StructTrain/TimeLearner/windows_process.py');runtime.update(executable=file_record(Path(sys.executable)),compiler=file_record(Path(sys.executable)),app_ini=file_record(c/'actual-source-binding.json'),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='readonly full primary compression and complete physical DATA projection of actual audited cap24',python_source_root=q['actor_commit'],windows_backend_sha256=backend['sha256']));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'projection-runtime.json',runtime)
 with _environment({n:runtime['loader_environment'].get(n)for n in('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B','-X','utf8',str(c/'project-and-pack.py'),str(c)],c,c/'projection-process',memory_bytes=16*1024**3,maximum_processes=16,maximum_wall_seconds=3600,lock_file=c/'projection.lock',cooperative_capture=False)
 write(c/'projection-process-result.json',result);assert result['execution']=='completed'and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured'and all_owned_closed(c/'projection-process'),'cap24_primary_projection_failed'
 projected=load(destination/'physical-projection.json');data=destination/'physical-model-DATA.json';assert projected['model_revision']==revision and file_record(data)==projected['output']and file_record(package)==package_record
 native=load(Path(q['runtime_manifest']['path']));assert capacity(10*1024**3),'cap24_native_conversion_capacity'
 name=q['conversion_job'];plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=file_record(data),runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk'],python_source=q['actor'],controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,conversion_spec=q['conversion_spec'],reference_amplitudes=q['reference_amplitudes']);write(c/'conversion-plan.json',plan);guard();prepare_conversion(c/'conversion-plan.json');write(c/'native-conversion-starting.json',dict(actual_source_model_revision=revision,source_training_outcome=execution['training_outcome'],source_completed_boundary=execution['completed_boundary'],identity_conversion=True,certificate_transfer_claimed=False,no_new_Train=True,scientific_verdict=None));convert(Path(plan['controls']))
 native_out=Path(plan['output']);converted=load(native_out/'terminal.json');assert converted['native_process_completed']and converted['physical_roundtrip_verified']and converted['explicit_conversion']and converted['training_certificate_transferred']is False and converted['calibration_confirmed']is False and all_owned_closed(native_out)
 guard();_source_snapshot(actor,q['actor_commit']);write(c/'terminal.json',dict(kind='timelearner_cap24_actual_primary_DATA_and_identity_conversion',schema_version=1,execution='completed',validity='valid',native_conversion_terminal=file_record(native_out/'terminal.json'),model_revision=converted['model_revision'],source_solo_revision=revision,source_original_training_outcome=execution['training_outcome'],source_completed_boundary=execution['completed_boundary'],actual_source_binding=file_record(c/'actual-source-binding.json'),source_full_audit=audit_record,compressed_primary=file_record(destination/'primary-pack-result.json'),physical_projection=file_record(destination/'physical-projection.json'),primary_external_M40_publication_pending=True,source_original_unchanged=True,calibration_or_classification_performed=False,no_native_Train=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_native_Train=True,scientific_verdict=None));raise
'''
auxiliary=r'''from pathlib import Path
import ctypes as C,json,sys,time
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());binding=json.loads((c/'actual-source-binding.json').read_bytes());sys.path.insert(0,q['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
_source_snapshot(Path(q['actor']),q['actor_commit']);source=Path(binding['source_package']['path']);assert file_record(source)==binding['source_package'];out=Path(q['projection_output']);begin=time.monotonic();files={}
for role,key in [('actual-training','original_job_output'),('original-case-controls','original_case'),('original-full-audit-controls','original_audit_control'),('original-pair-declaration','original_pair_controls')]:
 root=Path(binding[key])
 for p in root.rglob('*'):
  relative=p.relative_to(root)
  if '.git'in relative.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink()and not p.is_junction(),'primary_archive_path_alias'
  if p.is_file():files[role+'/'+relative.as_posix()]=p
files['actual-source-binding.json']=c/'actual-source-binding.json';files['queued-controls.bundle']=c/'controls.bundle'
native=json.loads(Path(q['runtime_manifest']['path']).read_bytes());executable=Path(native['executable']['path']);assert file_record(executable)==native['executable'];files['original-native-runtime/'+executable.name]=executable
assert len(files)<30000 and sum(p.stat().st_size for p in files.values())<=16*1024**3,'cap24_primary_archive_size_admission'
packed=create_native_bundle(files,out/'packed-primary',dictionary_bytes=32*1024**2,deduplicate_content=True)
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(out/'primary-pack-result.json',dict(kind='timelearner_cap24_complete_closed_primary_archive_prepared',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed-primary'/n)for n in('bundle.json','primary.tar.xz')},actual_native_executable_included=True,all_operating_system_dependencies_archived=False,external_M40_publication_and_independent_restore_pending=True,source_training_outcome=binding['training_outcome'],source_completed_boundary=binding['completed_boundary'],scientific_verdict=None))
r=project_file(source,out/'physical-model-DATA.json',expected_bytes=binding['source_package']['size'],expected_sha256=binding['source_package']['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);assert r['model_revision']==binding['model_revision']and r['training_certificate_transferred']is False;write(out/'physical-projection.json',r);_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'projection-worker-result.json',dict(execution='completed',source_training_outcome=binding['training_outcome'],source_completed_boundary=binding['completed_boundary'],wall_seconds=time.monotonic()-begin,source_history_retained=True,native_model_executed=False,scientific_verdict=None))
'''
ast.parse(worker);ast.parse(auxiliary);(c/'worker.py').write_bytes(worker.encode());(c/'project-and-pack.py').write_bytes(auxiliary.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
git('init','-q');git('add','request.json','worker.py','project-and-pack.py','.gitattributes');git('commit','-qm','Queue actual-audited cap24 primary archive complete physical DATA and identity conversion after cap8 closes');git('bundle','create',str(c/'controls.bundle'),'--all')
task='TimeLearner-Classic-cap24-DATA-conversion-ec3';command="& '"+sys.executable.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+task+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT48H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+task+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+task+"';instance=$i.InstanceGuid;registered=$true}|ConvertTo-Json -Compress"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr.decode(errors='replace')[-1000:];print(json.dumps(dict(dispatched=True,job=c.name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(r.stdout.decode('utf-8-sig')),actor_root=q['actor_commit'],actual_case_job_sha256=q['job_sha256'],exact_training_owner=owner,exact_cap8_owner=other,actual_native_conversion_not_yet_started=True,no_new_Train=True,no_new_threshold_selection=True,scientific_verdict=None)))
