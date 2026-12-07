from pathlib import Path
import ast,base64,importlib.util,json,shutil,subprocess,sys,traceback
def main():
 b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 api,k=_kernel();previous=b/'controls/cap8-readonly-audit16-dx11';original=b/'controls/Classic-candidate-cap-pair-dp17';case=b/'controls/classic-n0-length4-cap24-dp17'
 assert not live(api,k,load(previous/'owner.json')) and all(not live(api,k,load(p))for p in(previous/'audit-process').rglob('owned-process.json'))
 terminal=load(previous/'terminal.json');assert terminal['execution']=='completed'and terminal['all_processes_closed'];assert file_record(Path(terminal['full_primary_audit']['path']))==terminal['full_primary_audit'];assert terminal['full_primary_audit']['sha256']=='481375f24acd839215deceb4cbc8fa479a9ac00580e7c1e92eb3313ab2aeeb0f'
 failed=b/'controls/Classic-cap24-after-cap8-audit-dx26';assert not live(api,k,load(failed/'owner.json')) and load(failed/'exception.json')['reason']=="'str' object has no attribute 'is_file'"
 assert load(original/'tests-result.json')['successful'] and load(original/'tests-result.json')['run']==26
 assert load(case/'job.json')['sha256']=='632aa8a3f1823351e94dab93a3b6c1dbd4042079c4d5ba2a3601b87fde5b3713'and not Path(load(case/'specification.json')['output']).exists()
 c=b/'controls/Classic-cap24-after-cap8-audit-dx29';assert not c.exists();c.mkdir();(c/'original-case').mkdir()
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 for n in ['job.json','specification.json']:shutil.copyfile(case/n,c/'original-case'/n)
 shutil.copyfile(original/'audit.py',c/'audit.py');shutil.copyfile(original/'analysis-runtime.json',c/'analysis-runtime.json')
 controlled={n:file_record(case/n)for n in ['job.json','factor-job.json','specification.json','runtime.json','input/original-job.json','input/initial-state.json']};q=dict(kind='timelearner_Classic_predeclared_cap24_only_continuation',schema_version=1,source=str(source),source_root='177cc36df02caf33af859852bc7ef4e14fb7ddea',original_control=str(original),case=str(case),case_files=controlled,observer=str(observer),observer_sha256=file_record(observer)['sha256'],cap8_audit_terminal=file_record(previous/'terminal.json'),cap8_full_audit=terminal['full_primary_audit'],cap8_full_audit_process=file_record(previous/'audit-process-result.json'),original_conditions=file_record(original/'conditions.json'),original_declared_cases=file_record(original/'declared-cases.json'),original_tests=file_record(original/'tests-result.json'),analysis_runtime=file_record(original/'analysis-runtime.json'),audit_source=file_record(original/'audit.py'),audit_memory_bytes=16*1024**3,audit_wall_seconds=7200,original_Train_cap8_not_repeated=True,case24_job_sha256=load(case/'job.json')['sha256'],case24_condition_fingerprint=load(original/'conditions.json')['cases']['24']['fingerprint'],new_calibration_or_Test=False,scientific_verdict=None);write(c/'request.json',q)
 worker=r'''from pathlib import Path
import importlib.util,json,os,sys,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.prepared_count_training import run
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
observer=Path(q['observer']);assert file_record(observer)['sha256']==q['observer_sha256'];name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 _source_snapshot(source,q['source_root']);original=Path(q['original_control']);case=Path(q['case']);out=Path(load(case/'specification.json')['output']);assert not out.exists()
 for key in ['cap8_audit_terminal','cap8_full_audit','cap8_full_audit_process','original_conditions','original_declared_cases','original_tests','analysis_runtime','audit_source']:assert file_record(Path(q[key]['path']))==q[key]
 for name,record in q['case_files'].items():assert file_record(case/name)==record
 assert not live(api,k,load(original/'owner.json'));before=load(Path(q['cap8_audit_terminal']['path']));assert before['execution']=='completed'and before['all_processes_closed'];assert load(Path(q['cap8_full_audit_process']['path']))['all_processes_closed']and load(Path(q['cap8_full_audit_process']['path']))['runtime_provenance']=='loaded_files_captured'
 previous=Path(q['cap8_audit_terminal']['path']).parent;assert not live(api,k,load(previous/'owner.json'))and all(not live(api,k,load(p))for p in(previous/'audit-process').rglob('owned-process.json'))
 for n in ['audit.py','analysis-runtime.json']:
  old=q['audit_source'if n=='audit.py'else'analysis_runtime'];assert file_record(c/n)['sha256']==old['sha256']
 write(c/'cap24-starting.json',dict(job_sha256=q['case24_job_sha256'],condition_fingerprint=q['case24_condition_fingerprint'],cap8_full_primary_audit_passed=True,original_case24_declaration_unchanged=True,cap8_not_repeated=True,scientific_verdict=None));run(case)
 assert all(not live(api,k,load(p))for p in out.rglob('owned-process.json'))
 for name,record in q['case_files'].items():assert file_record(case/name)==record
 runtime=load(c/'analysis-runtime.json')
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'audit.py'),str(c),str(c/'original-case')],c,c/'audit-process',memory_bytes=q['audit_memory_bytes'],maximum_processes=32,maximum_wall_seconds=q['audit_wall_seconds'],lock_file=c/'audit.lock',cooperative_capture=False)
 write(c/'audit-process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'cap24_complete_primary_audit_failed'
 proof=load(c/'original-case/full-primary-audit.json');write(c/'terminal.json',dict(execution='completed',validity='valid',case24_full_primary_audit=file_record(c/'original-case/full-primary-audit.json'),training_outcome=proof['training_outcome'],completed_boundary=proof['completed_boundary'],original_case24_declaration_unchanged=True,cap8_not_repeated=True,recognition_not_yet_evaluated=True,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),cap8_not_repeated=True,no_automatic_native_restart=True,scientific_verdict=None));raise
'''
 ast.parse(worker);(c/'worker.py').write_bytes(worker.encode());(c/'.gitattributes').write_bytes(b'* -text\n')
 git=lambda *args:subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','user.name=TimeLearner worker','-c','user.email=timelearner@local','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('add','request.json','worker.py','audit.py','analysis-runtime.json','original-case','.gitattributes');git('commit','-qm','Continue only predeclared Classic cap24 after complete cap8 primary audit');git('bundle','create',str(c/'controls.bundle'),'--all')
 exe=load(c/'analysis-runtime.json')['executable']['path'];name='TimeLearner-Classic-cap24-dx29';command="& '"+exe.replace("'","''")+"' -B '"+str(c/'worker.py').replace("'","''")+"' '"+str(c).replace("'","''")+"' *> '"+str(c/'worker.log').replace("'","''")+"'; exit $LASTEXITCODE";encoded=base64.b64encode(command.encode('utf-16-le')).decode()
 script="$ErrorActionPreference='Stop';$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$exists=$false;try{$null=$f.GetTask('"+name+"');$exists=$true}catch{};if($exists){throw 'task_already_exists'};$old=$f.GetTask('TimeLearner-windows-DATA3-sdk43-native-dh15');$d=$s.NewTask(0);$d.Principal.UserId=$old.Definition.Principal.UserId;$d.Principal.LogonType=$old.Definition.Principal.LogonType;$d.Principal.RunLevel=$old.Definition.Principal.RunLevel;$d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT18H';$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand "+encoded+"';$a.WorkingDirectory='"+str(c).replace("'","''")+"';$t=$f.RegisterTaskDefinition('"+name+"',$d,6,$d.Principal.UserId,$null,$d.Principal.LogonType);$i=$t.Run($null);@{task='"+name+"';instance=$i.InstanceGuid;registered=$true;principal_logon_type=$d.Principal.LogonType;principal_run_level=$d.Principal.RunLevel}|ConvertTo-Json -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr.decode(errors='replace')[-1000:];print(json.dumps(dict(dispatched=True,task=json.loads(r.stdout.decode('utf-8-sig')),control=str(c),controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),original_case24_job_sha256=q['case24_job_sha256'],condition_fingerprint=q['case24_condition_fingerprint'],cap8_full_audit_verified=True,cap8_Train_not_repeated=True,native_training_started_not_yet_observed=True,scientific_verdict=None)))
try:main()
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
