from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-measured-count-native-win-a3';head='80330fc51c4713c7bd1936be98e43ec0217b2337'
 def git(*a,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*a],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 prior=b/'controls/windows-closed-measured-count-primary-audit-i1';closed=json.loads((prior/'terminal.json').read_bytes());assert closed['execution']=='completed' and closed['full_primary_audit_complete'] and closed['actual_training_outcome']=='budget_exhausted'
 original=b/'controls/windows-branch-measured-count-M4-a3';source_spec=json.loads((original/'specification.json').read_bytes())
 name='windows-measured-count-stopped-baseline-k1';c=b/'controls'/name;output=b/'jobs'/name;inputs=b/'jobs'/(name+'-inputs')
 assert not any(p.exists() for p in (c,output,inputs));c.mkdir()
 declaration=dict(kind='timelearner_stopped_baseline_preparation',schema_version=1,source_native=str(b/'jobs/windows-branch-measured-count-M4-a3/train/native'),source_proof=str(b/'jobs/windows-closed-measured-count-primary-audit-i1/tmp/matched-count-training-audit.json'),source_audit=str(prior/'source-audit.json'),template_envelope=str(b/'jobs/windows-prepared-long-model-threshold-a2-inputs/native-job-source.json'),native_runtime=str(original/'runtime.json'),sdk_source=source_spec['sdk_source'],destination=str(c),inputs=str(inputs),output=str(output),run_id='branch-measured-count-M4/stopped-baseline/windows-k1',python_source=str(actor))
 (c/'declaration.json').write_text(json.dumps(declaration,indent=2)+'\n',encoding='utf-8',newline='\n')
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(n,v):
 with (c/n).open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
 (c/'state.json').write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n')
def runtime_for(operation):
 r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py')
 assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'orchestration.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role=operation,windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);return r
def bounded(stage,args,seconds):
 state(stage);r=runtime_for(stage);write(stage+'-runtime.json',r)
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',*args],Path(d['actor']),c/(stage+'-process'),memory_bytes=16*1024**3,maximum_processes=16,maximum_wall_seconds=seconds,lock_file=Path(d['base'])/'locks/worker.lock',cooperative_capture=False)
 write(stage+'-result.json',result)
 assert result['execution']=='completed' and result['all_processes_closed'],stage+'_not_completed'
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p
 write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>17*1024**3,'insufficient_memory_after_closed_Train'
 bounded('prepare',['-m','Scripts.StructTrain.TimeLearner.prepare_stopped_baseline',str(c/'declaration.json')],3600)
 proposal=json.loads((c/'proposal.json').read_bytes());assert proposal['native_execution_started'] is False and proposal['trials']==8 and proposal['original_outcome']=='budget_exhausted'
 state('native-eight-pattern-baseline')
 with (c/'executor-stdout.log').open('wb') as stdout,(c/'executor-stderr.log').open('wb') as stderr:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(c/'worker.py'),'--controls',str(c)],cwd=d['actor'],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,'baseline_executor_failed'
 terminal=json.loads((Path(d['output'])/'terminal.json').read_bytes());assert terminal['native_process_completed']
 bounded('audit',['-m','Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic','--controls',str(c),'--output',str(c/'independent-audit.json')],7200)
 audit=json.loads((c/'independent-audit.json').read_bytes());assert audit['kind']=='timelearner_prepared_diagnostic_independent_audit' and audit['complete_source_history_audited']
 write('orchestration-terminal.json',dict(execution='completed',validity='valid',source_root=d['source_root'],source_model_revision=audit['source_model_revision'],baseline_counts=audit['native_evidence']['metrics']['pooled_counts'],full_evaluation_audit_complete=True,training_completed=False,classification_after_threshold_not_yet_run=True,next_operation='same_matrix_threshold_proposal_and_actual_confirmation',scientific_verdict=None))
 state('completed-baseline-and-independent-audit')
except BaseException as error:
 write('orchestration-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 (c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 d=dict(base=str(b),actor=str(actor),source_root=head,sdk_source=source_spec['sdk_source'],native_runtime=str(original/'runtime.json'),output=str(output),supervisor_sha256=file_record(c/'supervisor.py')['sha256'],memory_bytes=16*1024**3)
 (c/'orchestration.json').write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)])
 (c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Prepare actual stopped N0 model then native eight-pattern baseline and full audit',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text
 text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT8H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0,'baseline_task_dispatch_failed'
 task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,source_root=head,controls_commit=commit,task=task,source_model_revision='b3286d53576e57d37b753b244b8e6261a97086f034bc6cf7efbd610410ff9b23',source_Train_not_restarted=True,stages=['complete-source-preparation','native-eight-pattern-baseline','full-independent-evaluation-audit'],scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
