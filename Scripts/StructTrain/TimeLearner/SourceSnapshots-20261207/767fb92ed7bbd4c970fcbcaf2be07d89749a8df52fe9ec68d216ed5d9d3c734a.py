from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-threshold-confirmation-win-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 head='55138b26b173ba5cfb907d02829505280752dd3d';assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 source=b/'jobs/windows-branch-count-m4-a3';audit=b/'controls/windows-closed-count-primary-audit-a2';a=json.loads((audit/'terminal.json').read_bytes());assert a['full_primary_audit_complete'] and a['actual_training_outcome']=='budget_exhausted'
 for phase in ('preflight','factor-preflight','train'):
  p=source/phase/'process/result.json';v=json.loads(p.read_bytes());assert v['execution']=='completed' and v['all_processes_closed']
 name='windows-count-closed-primary-restoration-a1';c=b/'controls'/name;o=b/'jobs'/name;assert not c.exists() and not o.exists();c.mkdir();o.mkdir()
 worker=r'''from pathlib import Path
import ctypes as C,json,os,shutil,sys,time
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
base=Path('C:/Projects/TimeLearnerWorker');bundle=base/'jobs/windows-count-closed-primary-collection-a1/primary-bundle/bundle.json';archive=bundle.with_name('primary.tar.xz');before=file_record(archive);assert before['size']==46751168 and before['sha256']=='ead9ece2ef1b47f64ead31aace912e8e743ef3b0929dd00c602ca14564ae42ca'
output=Path(d['output']).resolve(strict=True);cache=output/'verified-restore';assert not cache.exists();start=time.monotonic();restoration=restore_native_bundle(bundle,cache,compatibility=RETAIN_ALIASES)
assert restoration['archive_members_verified']==3118 and restoration['retained_regular_files']==3118 and not restoration['source_archive_modified'] and not restoration['native_execution_attested']
assert file_record(archive)==before
cache=cache.resolve(strict=True);assert cache.is_relative_to(output) and cache.parent==output and cache.name=='verified-restore','disposable_restoration_cache_scope'
shutil.rmtree(cache)
result=dict(kind='timelearner_windows_count_complete_primary_restoration',schema_version=1,archive=before,bundle=file_record(bundle),restoration=restoration,all_original_member_bytes_verified=True,producer_original_files_unchanged=True,verification_on_separate_tree_on_Windows=True,independent_host_verification=False,disposable_verified_cache_removed=not cache.exists(),seconds=time.monotonic()-start,scientific_verdict=None)
(output/'restoration-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
'''
 supervisor=r'''from pathlib import Path
import ctypes as C,json,os,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(n,v):(c/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>4*1024**3,'collection_auxiliary_memory_admission'
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256'] and file_record(Path(d['audit_record']['path']))==d['audit_record']
 r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Restore and hash every completed N0 primary member at low priority; no model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write('runtime.json',r)
 with _environment({key:r['loader_environment'].get(key) for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600,lock_file=c/'collection.lock',cooperative_capture=False)
 write('process-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'],'complete_primary_collection_failed'
 write('terminal.json',dict(execution='completed',validity='valid',primary_restoration_complete=True,all_processes_closed=True,output=d['output'],native_execution_attested=False,source_files_not_removed=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 (c/'worker.py').write_text(worker,encoding='utf-8',newline='\n');(c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 roots={'original-job':str(source),'original-controls':str(b/'controls/windows-branch-count-m4-a3'),'primary-audit-controls':str(audit),'primary-audit-output':str(b/'jobs/windows-closed-count-primary-audit-a2')}
 d=dict(actor=str(actor),source_root=head,source_training_job=source.name,roots=roots,output=str(o),audit_record=file_record(audit/'terminal.json'),native_runtime=str(b/'controls/windows-branch-count-m4-a3/runtime.json'),worker_sha256=file_record(c/'worker.py')['sha256'],model_revision='53a459de5082d318f1737d09b478cf574327cb4bc0a88dc51d438ee69cf2daa9')
 (c/'specification.json').write_text(json.dumps(d,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Verify every original N0 primary member in a separate disposable tree',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT2H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0
 task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,source_root=head,task=task,memory_bytes=2*1024**3,maximum_wall_seconds=3600,low_priority_byte_restoration=True,no_native_model_run=True,original_source_files_not_removed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
