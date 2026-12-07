from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-DATA-pipeline-win-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 head='cc6f271ec37a631994e22b6bf2973afe1e9ce4ea';assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 previous=json.loads((b/'controls/windows-measured-count-closed-primary-collection-s1/process-result.json').read_bytes());assert previous['all_processes_closed'] and previous['returncode']==0
 failed=json.loads((b/'controls/windows-measured-count-calibration-primary-collection-v1/process-result.json').read_bytes());assert failed['all_processes_closed']and failed['returncode']==1
 source=b/'jobs/windows-measured-count-stopped-threshold-k1';audit=b/'controls/windows-measured-count-stopped-threshold-k1';a=json.loads((audit/'orchestration-terminal.json').read_bytes());assert a['execution']=='completed' and a['full_actual_evaluation_audit_complete'] and a['actual_counts']['TP']==1 and a['actual_counts']['TN']==5 and a['actual_counts']['FP']==2
 for name in ('windows-measured-count-stopped-baseline-k1','windows-measured-count-stopped-threshold-k1'):
  v=json.loads((b/'jobs'/name/'process-result.json').read_bytes());assert v['execution']=='completed' and v['all_processes_closed']
 name='windows-measured-count-calibration-primary-collection-v2';c=b/'controls'/name;o=b/'jobs'/name;assert not c.exists() and not o.exists();c.mkdir();o.mkdir()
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
assert sum(p.stat().st_size for p in sources.values())==d['expected_source_bytes']<=13*1024**3,'collection_total_bound'
native_names={n for n in closed['calibrated-job'] if n.startswith('native/')};assert all('calibrated-job/native/trial-'+str(i)+'.json' in sources for i in range(8))
bundle=create_native_bundle(sources,Path(d['output'])/'primary-bundle',dictionary_bytes=64*1024**2,deduplicate_content=True)
assert bundle['archive_bytes']<=512*1024**2
for prefix,directory in d['roots'].items():
 root=Path(directory);actual={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size) for p in root.rglob('*') if '.git' not in p.relative_to(root).parts and p.suffix.lower()!='.ps1' and p.is_file()}
 assert actual==closed[prefix],'collection_namespace_changed'
result=dict(kind='timelearner_windows_count_calibration_and_decision_primary_collection',schema_version=1,source_root=d['source_root'],source_training_job=d['source_training_job'],full_primary_audit_record=d['audit_record'],source_original_outcome='budget_exhausted',model_revision=d['model_revision'],native_primary_files=len(native_names),actual_same_matrix_counts=d['actual_counts'],members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=bundle['archive_sha256'],archive_path=str(Path(d['output'])/'primary-bundle/primary.tar.xz'),bundle_path=str(Path(d['output'])/'primary-bundle/bundle.json'),source_namespace_unchanged=True,all_member_hashes_checked_after_pack=True,source_files_not_removed=True,excluded_metadata=['control Git directories','ScheduledTask PowerShell launchers'],collected_with_existing_portable_primary=True,seconds=time.monotonic()-start,training_completed=False,scientific_verdict=None)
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
 roots={'baseline-job':str(b/'jobs/windows-measured-count-stopped-baseline-k1'),'baseline-controls':str(b/'controls/windows-measured-count-stopped-baseline-k1'),'calibrated-job':str(source),'calibrated-controls':str(audit),'baseline-inputs':json.loads((b/'controls/windows-measured-count-stopped-baseline-k1/specification.json').read_bytes())['inputs'],'calibrated-inputs':json.loads((audit/'specification.json').read_bytes())['inputs']}
 d=dict(actor=str(actor),source_root=head,source_training_job='windows-branch-measured-count-M4-a3',actual_counts=a['actual_counts'],expected_source_bytes=12712327620,roots=roots,output=str(o),audit_record=file_record(audit/'independent-audit.json'),native_runtime=str(b/'controls/windows-branch-measured-count-M4-a3/runtime.json'),worker_sha256=file_record(c/'worker.py')['sha256'],model_revision='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970')
 (c/'specification.json').write_text(json.dumps(d,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Collect complete measured-count baseline and actual threshold observations with all inputs',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT2H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0
 task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,source_root=head,task=task,memory_bytes=2*1024**3,maximum_wall_seconds=3600,low_priority_streaming_collection=True,no_native_model_run=True,original_source_files_not_removed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
