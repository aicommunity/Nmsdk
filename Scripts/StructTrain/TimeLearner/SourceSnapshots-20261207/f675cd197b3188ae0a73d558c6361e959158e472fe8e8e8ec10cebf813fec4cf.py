from pathlib import Path
import ast,ctypes as C,json,os,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();prior=b/'controls/windows-delay-fixture-closed-audit-native18-queue-ax40';assert not live(api,k,json.loads((prior/'owner.json').read_bytes()))
op=b/'archive-transfers/Delay-complete-proof-ax44';assert not op.exists();op.mkdir(parents=True)
worker=r'''from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';op=b/'archive-transfers/Delay-complete-proof-ax44';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
try:
 roots={'previous-controls':b/'controls/windows-delay-closed-audit-native132-queue-av26','fixed-controls':b/'controls/windows-delay-fixture-closed-audit-native18-queue-ax40','previous-native132':b/'jobs/windows-delay-candidate-native132-av26','previous-artifact-audit':b/'jobs/windows-delay-candidate-closed-build-audit-av26','fixed-native18':b/'jobs/windows-delay-fixture-native18-ax40','fixed-artifact-audit':b/'jobs/windows-delay-fixture-closed-build-audit-ax40','fixed-build-metadata':b/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3','previous-build-metadata':b/'jobs/windows-delay-candidate-native-sdk-build-av3'}
 sources={}
 for role,root in roots.items():
  assert root.is_dir()
  for folder,children,names in os.walk(root,followlinks=False):
   children[:]=[n for n in children if n!='.git']
   for name in names:
    p=Path(folder)/name;assert p.is_file()and not p.is_symlink()and not p.is_junction();sources[role+'/'+p.relative_to(root).as_posix()]=p
 for role in('previous-controls','fixed-controls'):
  p=op/(role+'-final.bundle');subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(roots[role]),'bundle','create',str(p),'--all'],capture_output=True,timeout=60,check=True,creationflags=subprocess.CREATE_NO_WINDOW);sources[role+'/final-history.bundle']=p
 sources['publication/worker.py']=op/'archive-worker.py';sources['publication/controls.bundle']=op/'controls.bundle'
 size=sum(p.stat().st_size for p in sources.values());assert size<4*1024**3
 (op/'progress.json').write_text(json.dumps(dict(stage='compressing_all_primary_including132_native_data',members=len(sources),expanded_input_bytes=size))+'\n')
 bundle=create_native_bundle(sources,op/'package',dictionary_bytes=16*1024**2,deduplicate_content=True)
 result=dict(kind='timelearner_complete_Windows_Delay_proof_archive',schema_version=1,members=len(sources),expanded_bytes=bundle['expanded_bytes'],archive_bytes=bundle['archive_bytes'],archive=file_record(op/'package/primary.tar.xz'),bundle=file_record(op/'package/bundle.json'),previous132_and_fixed18_primary_preserved=True,current_control_histories_included=True,independent_restoration_pending=True,scientific_verdict=None)
 (op/'archive-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
except BaseException as e:
 (op/'archive-exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc()),indent=2)+'\n');raise
'''
supervisor=r'''from pathlib import Path
import ctypes as C,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';op=b/'archive-transfers/Delay-complete-proof-ax44';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
import Scripts.StructTrain.TimeLearner.windows_process as backend
def write(n,v):(op/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
try:
 api=_Windows();kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
 manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=source_closure(source),executable=file_record(Path(sys.executable)),app_ini=file_record(op/'operation.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),build_flags=dict(role='archive_closed_native_primary;no_new_models',windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),loader_environment={key:os.environ.get(key)for key in('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write('runtime.json',manifest)
 result=execute(manifest,['-B','-X','utf8',str(op/'archive-worker.py')],op,op/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800,lock_file=b/'locks/worker.lock');write('process-result.json',result)
 assert result['execution']=='completed'and result['all_processes_closed']and result['returncode']==0
 write('terminal.json',dict(execution='completed',archive=json.loads((op/'archive-result.json').read_bytes()),native_tests_not_repeated=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
'''
ast.parse(worker);ast.parse(supervisor);(op/'archive-worker.py').write_text(worker,encoding='utf-8',newline='\n');(op/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n');(op/'operation.json').write_text(json.dumps(dict(kind='closed_Delay_proof_archive',previous_native_cases=132,fixed_Delay_cases=18,maximum_expanded_bytes=4*1024**3,scientific_verdict=None))+'\n');(op/'.gitattributes').write_text('* -text\n')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(op),*args],stderr=subprocess.PIPE,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
git('init','--initial-branch=codex/Delay-complete-primary-archive');git('config','user.name','TimeLearner worker');git('config','user.email','timelearner-worker@localhost');git('add','--','archive-worker.py','supervisor.py','operation.json','.gitattributes');git('commit','-m','Archive all completed132 and corrected18 native primary evidence');git('bundle','create',str(op/'controls.bundle'),'--all')
line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(op/'supervisor.py')]);(op/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(op/'supervisor.stdout.log')+'" 2>"'+str(op/'supervisor.stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
ps=r"""$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$d=$s.NewTask(0);$u=[Security.Principal.WindowsIdentity]::GetCurrent().Name;$d.Principal.UserId=$u;$d.Principal.LogonType=2;$d.Settings.Enabled=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.ExecutionTimeLimit='PT1H';$d.Settings.MultipleInstances=2;$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false;$a=$d.Actions.Create(0);$a.Path='C:\Windows\System32\cmd.exe';$a.Arguments='/d /c "C:\Projects\TimeLearnerWorker\archive-transfers\Delay-complete-proof-ax44\launch.cmd"';$a.WorkingDirectory='C:\Projects\TimeLearnerWorker';$n=$f.RegisterTaskDefinition('TimeLearnerArchive-Delay-proof-ax44',$d,2,$u,$null,2,$null);$null=$n.Run($null);@{state=$n.State;instances=$n.GetInstances(0).Count}|ConvertTo-Json -Compress"""
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0,p.stderr.decode(errors='replace')[-1500:]
print(json.dumps(dict(task='TimeLearnerArchive-Delay-proof-ax44',task_state=json.loads(p.stdout.decode('utf-8-sig')),controls_commit=git('rev-parse','HEAD'),operation=str(op),all132_primary_retained=True,native_tests_not_repeated=True,scientific_verdict=None)))
