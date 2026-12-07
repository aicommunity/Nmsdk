from pathlib import Path
import ast,ctypes as C,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import file_record
old=b/'controls/windows-two-sweep-recognition-at29/baseline';spec=json.loads((old/'specification.json').read_bytes());prior=json.loads((Path(spec['output'])/'process-result.json').read_bytes())
assert task('TimeLearner-windows-two-sweep-recognition-at29')==dict(last_result=1,instances=0,state=3)
assert prior['execution']=='process_error'and prior['returncode']==2 and prior['all_processes_closed']and prior['runtime_provenance']=='loaded_files_captured'
assert spec['memory_bytes']==16*1024**3
class Memory(C.Structure):
 _fields_=[('dwLength',C.c_ulong),('dwMemoryLoad',C.c_ulong),('ullTotalPhys',C.c_ulonglong),('ullAvailPhys',C.c_ulonglong),('ullTotalPageFile',C.c_ulonglong),('ullAvailPageFile',C.c_ulonglong),('ullTotalVirtual',C.c_ulonglong),('ullAvailVirtual',C.c_ulonglong),('ullAvailExtendedVirtual',C.c_ulonglong)]
m=Memory();m.dwLength=C.sizeof(m);assert C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m));assert m.ullAvailPhys>18*1024**3+512*1024**2 and m.ullAvailPageFile>18*1024**3,'insufficient_memory_for_single18GiB_diagnostic'
rejected=b/'jobs/windows-two-sweep-recognition-memory20-az4/process-result.json';failure=json.loads(rejected.read_bytes());assert failure['reason']=='insufficient_windows_available_memory'and failure['child_resumed']is False and not(rejected.parent/'process/owned-process.json').exists();assert task('TimeLearner-windows-two-sweep-recognition-memory20-az4')==dict(last_result=1,instances=0,state=3)
name='windows-two-sweep-recognition-memory18-az13';c=b/'controls'/name;out=b/'jobs'/name;assert not c.exists()and not out.exists();c.mkdir()
worker=(old/'worker.py').read_bytes();assert file_record(old/'worker.py')['sha256']==spec['worker_sha256'];(c/'worker.py').write_bytes(worker);(c/'runtime.json').write_bytes((old/'runtime.json').read_bytes())
spec.update(job_id=name,output=str(out),memory_bytes=18*1024**3);(c/'specification.json').write_text(json.dumps(spec,indent=2)+'\n')
binding=dict(kind='timelearner_same_model_single_memory_sensitivity_attempt',schema_version=1,original_controls=str(old),original_process=file_record(Path(json.loads((old/'specification.json').read_bytes())['output'])/'process-result.json'),original_memory_bytes=16*1024**3,new_memory_bytes=18*1024**3,available_commit_bytes=m.ullAvailPageFile,exact_same_native_job=True,original_inputs_reused_read_only=True,source_package_sha256=spec['source_package_sha256'],source_model_revision=spec['source_model_revision'],resolved_job_sha256=spec['resolved_job_sha256'],same_executable_and_runtime=True,scientific_parameters_and_trials_unchanged=True,source_Train_restarted=False,DATA_export_memory_issue_remains_open=True,scientific_verdict=None)
(c/'binding.json').write_text(json.dumps(binding,indent=2)+'\n')
supervisor=r'''from pathlib import Path
import ctypes as C,json,os,subprocess,sys,traceback
c=Path(sys.argv[1]);spec=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,spec['python_source']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'queue-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 with(c/'worker.stdout.log').open('xb')as stdout,(c/'worker.stderr.log').open('xb')as stderr:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(c/'worker.py'),'--controls',str(c)],cwd=spec['python_source'],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
 out=Path(spec['output']);result=json.loads((out/'process-result.json').read_bytes())
 if result.get('reason')=='insufficient_windows_available_memory' and result.get('child_resumed')is False and not(out/'process/owned-process.json').exists():
  write(c/'not-executed.json',dict(reason=result['reason'],native_started=False,no_owned_native_process_record=True,source_Train_restarted=False,scientific_verdict=None));raise RuntimeError('native_admission_rejected_before_CreateProcess')
 assert result.get('all_processes_closed')is True,'native_group_not_closed'
 write(c/'terminal.json',dict(worker_returncode=p.returncode,process_execution=result['execution'],native_returncode=result['returncode'],all_processes_closed=True,native_terminal_present=(out/'terminal.json').is_file(),source_Train_restarted=False,scientific_verdict=None))
 assert p.returncode==0 and result['execution']=='completed'and(out/'terminal.json').is_file(),'same_model_memory18_attempt_failed'
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),source_Train_restarted=False,scientific_verdict=None));raise
'''
ast.parse(supervisor);(c/'supervisor.py').write_bytes(supervisor.encode());cmd=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_bytes(('@echo off\r\ncd /d "'+str(actor)+'"\r\n'+cmd+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n').encode('ascii'));(c/'.gitattributes').write_text('* -text\n')
(c/'.gitignore').write_text('queue-*\n*.log\nterminal.json\nexception.json\ncontrols.bundle\n')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60).decode().strip()
git('init','--initial-branch=codex/same-model-memory18-diagnostic');git('config','user.name','TimeLearner worker');git('config','user.email','timelearner-worker@localhost');git('add','.');git('commit','-qm','Bound one same-model recognition memory sensitivity attempt without repeating Train');git('bundle','create',str(c/'controls.bundle'),'--all')
ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$old=$f.GetTask('TimeLearner-windows-two-sweep-recognition-at29');$d=$old.Definition;$d.Actions.Clear();$a=$d.Actions.Create(0);$a.Path='C:\\Windows\\System32\\cmd.exe';$a.Arguments='/d /c \""+str(c/'launch.cmd')+"\"';$a.WorkingDirectory='"+str(c)+"';$d.RegistrationInfo.Description='One bounded18GiB same-model diagnostic after closed16GiB failure; Train unchanged';$d.Settings.ExecutionTimeLimit='PT4H';$n=$f.RegisterTaskDefinition('TimeLearner-"+name+"',$d,6,$null,$null,$d.Principal.LogonType);$null=$n.Run($null);@{state=$n.State;last_result=$n.LastTaskResult;instances=$n.GetInstances(0).Count}|ConvertTo-Json -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0,p.stderr.decode(errors='replace')[-1200:];r=dict(dispatched=True,job=name,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),task=json.loads(p.stdout.decode('utf-8-sig')),binding=binding,scientific_verdict=None);(c/'dispatch.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
