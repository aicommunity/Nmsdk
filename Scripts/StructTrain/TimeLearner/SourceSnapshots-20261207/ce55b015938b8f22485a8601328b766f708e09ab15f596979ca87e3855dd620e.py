from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-frozen-study-win-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 head='30e07bb4a0e753e1b88fb72bd8009e270ffdf973';assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 source=b/'jobs/windows-measured-count-frozen-new-foils-s1';audit=b/'controls/windows-measured-count-frozen-new-foils-s1';a=json.loads((source/'terminal.json').read_bytes());assert a['execution']=='completed' and a['validity']=='valid' and a['frozen_model_verified'] and a['complete_native_observations'] and a['new_foils_excluded_from_calibration'] and a['trials']==27
 orchestration=json.loads((audit/'orchestration-terminal.json').read_bytes());assert orchestration['execution']=='completed' and orchestration['validity']=='valid' and orchestration['complete_audited_trials']==27
 task_text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-frozen-new-foils-s1');@{instances=$t.GetInstances(0).Count;state=$t.State}|ConvertTo-Json -Compress"
 task=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',task_text],creationflags=subprocess.CREATE_NO_WINDOW).decode('utf-8-sig'));assert task['instances']==0 and task['state']==3
 process=json.loads((source/'process-result.json').read_bytes());assert process['execution']=='completed' and process['all_processes_closed'] and process['runtime_provenance']=='loaded_files_captured'
 assert a['model_revision']=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970' and a['threshold']==.0858575482028458 and a['condition_fingerprint']==json.loads((audit/'specification.json').read_bytes())['condition_fingerprint']
 import importlib.util
 kernel_path=b/'source-measured-count-native-win-a2/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py'
 kernel_spec=importlib.util.spec_from_file_location('archive_existing_science_kernel',kernel_path);kernel_checks=importlib.util.module_from_spec(kernel_spec);kernel_spec.loader.exec_module(kernel_checks)
 kernel_proof=kernel_checks.verify_original_kernel(json.loads((source/'process/owned-process.json').read_bytes()))
 name='windows-measured-count-new-foil-primary-collection-e1';c=b/'controls'/name;o=b/'jobs'/name;assert not c.exists() and not o.exists();c.mkdir();o.mkdir()
 worker=r'''from pathlib import Path
import ctypes as C,json,os,stat,sys,time
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
start=time.monotonic();sources={};closed={}
import shutil
assert shutil.disk_usage(c).free>3*1024**3,'collection_disk_headroom'
for prefix,directory in d['roots'].items():
 root=Path(directory).resolve(strict=True);names={};excluded=[]
 for p in sorted(root.rglob('*')):
  relative=p.relative_to(root)
  if '.git' in relative.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink() and not p.is_junction(),'collection_source_alias'
  if p.is_dir():continue
  assert p.is_file() and stat.S_ISREG(p.stat().st_mode) and '.private.' not in p.name
  size=p.stat().st_size;assert size<=2*1024**3,'collection_file_bound'
  names[relative.as_posix()]=dict(bytes=size);sources[prefix+'/'+relative.as_posix()]=p
 closed[prefix]=names
assert sum(p.stat().st_size for p in sources.values())<=256*1024**2,'collection_total_bound'
native_names={n for n in closed['study-job'] if n.startswith('native/')};assert all('study-job/native/trial-'+str(i)+'.json' in sources for i in range(27))
bundle=create_native_bundle(sources,Path(d['output'])/'primary-bundle',dictionary_bytes=64*1024**2,deduplicate_content=True)
assert bundle['archive_bytes']<=512*1024**2
for prefix,directory in d['roots'].items():
 root=Path(directory);actual={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size) for p in root.rglob('*') if '.git' not in p.relative_to(root).parts and p.suffix.lower()!='.ps1' and p.is_file()}
 assert actual==closed[prefix],'collection_namespace_changed'
result=dict(kind='timelearner_windows_count_new_foil_primary_collection',schema_version=1,source_root=d['source_root'],source_scientific_job=d['source_scientific_job'],full_primary_audit_record=d['audit_record'],source_original_training_outcome='budget_exhausted',model_revision=d['model_revision'],native_primary_files=len(native_names),actual_new_foil_counts=d['counts'],fixed_model_and_threshold=True,new_foil_trials=27,original_target_control_preserved=True,condition_fingerprint=d['condition_fingerprint'],members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=bundle['archive_sha256'],archive_path=str(Path(d['output'])/'primary-bundle/primary.tar.xz'),bundle_path=str(Path(d['output'])/'primary-bundle/bundle.json'),source_namespace_unchanged=True,all_member_hashes_checked_after_pack=True,source_files_not_removed=True,excluded_metadata=['control Git directories','ScheduledTask PowerShell launchers'],collected_with_existing_portable_primary=True,seconds=time.monotonic()-start,training_completed=False,scientific_verdict=None)
(Path(d['output'])/'collection-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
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
 r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Stream immutable completed N0 primary bytes at low priority; no new model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write('runtime.json',r)
 with _environment({key:r['loader_environment'].get(key) for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600,lock_file=c/'collection.lock',cooperative_capture=False)
 write('process-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'],'complete_primary_collection_failed'
 write('terminal.json',dict(execution='completed',validity='valid',primary_collection_complete=True,all_processes_closed=True,output=d['output'],central_archive_transfer_pending=True,source_files_not_removed=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 (c/'worker.py').write_text(worker,encoding='utf-8',newline='\n');(c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 roots={'study-job':str(source),'study-inputs':str(b/'jobs/windows-measured-count-frozen-new-foils-s1-inputs'),'study-controls':str(audit),'source-DATA-job':str(b/'jobs/windows-measured-count-recognition-physical-replay-q1'),'source-DATA-controls':str(b/'controls/windows-measured-count-recognition-physical-replay-q1'),'source-DATA-inputs':str(b/'jobs/windows-measured-count-recognition-physical-replay-q1-inputs')}
 d=dict(actor=str(actor),source_root=head,source_scientific_job=source.name,counts=a['counts'],condition_fingerprint=a['condition_fingerprint'],roots=roots,output=str(o),audit_record=file_record(source/'audit.json'),native_runtime=str(b/'controls/windows-branch-measured-count-M4-a3/runtime.json'),worker_sha256=file_record(c/'worker.py')['sha256'],model_revision='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970')
 (c/'specification.json').write_text(json.dumps(d,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Collect closed actual count new-foil matrix with all primary observations and frozen DATA source',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT2H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0
 task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,source_root=head,task=task,memory_bytes=2*1024**3,maximum_wall_seconds=3600,low_priority_streaming_collection=True,no_native_model_run=True,original_source_files_not_removed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
