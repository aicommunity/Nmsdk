from pathlib import Path
import ast,json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-frozen-study-win-a1';head='30e07bb4a0e753e1b88fb72bd8009e270ffdf973';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 checks=b/'controls/windows-frozen-study-preparation-validation-a1/terminal.json';accepted=json.loads(checks.read_bytes());assert accepted['passed']and accepted['process']['all_processes_closed']and accepted['validation']['executed_tests']==6 and not accepted['validation']['failures']and not accepted['validation']['errors']and not accepted['validation']['skipped']
 source=b/'controls/windows-measured-count-recognition-physical-replay-q1';original=json.loads((source/'specification.json').read_bytes())
 name='windows-measured-count-frozen-new-foils-s1';c=b/'controls'/name;assert not c.exists();c.mkdir()
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):(c/'state.json').write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n')
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-physical-export-replay-queue-q1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20,check=True);return json.loads(p.stdout.decode('utf-8-sig'))
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']and file_record(Path(d['accepted_validation']['path']))==d['accepted_validation']
 state('waiting-for-full-physical-DATA-replay-closure');chain=Path(d['previous_chain']);begun=time.monotonic()
 while True:
  if(c/'cancel.request').exists():raise RuntimeError('new_foil_queue_cancelled')
  if time.monotonic()-begun>10800:raise TimeoutError('DATA_replay_not_closed_within_wait_budget')
  if(chain/'exception.json').exists():raise RuntimeError('DATA_replay_failed_no_substitute_model')
  p=chain/'terminal.json'
  if p.exists():
   previous=json.loads(p.read_bytes());assert previous['execution']=='completed'and previous['all_eight_DATA_waveforms_and_events_preserved']
   t=task()
   if t['state']==3 and t['instances']==0:
    assert t['last_result']==0
    process=Path(d['source_output'])/'process-result.json';q=json.loads(process.read_bytes());assert q['execution']=='completed'and q['all_processes_closed']and q['runtime_provenance']=='loaded_files_captured'
    write(c/'previous-replay-closure.json',dict(task=t,chain_terminal=file_record(p),native_process=file_record(process),actual_model_revision=previous['model_revision'],threshold=previous['threshold'],source_counts=previous['counts']));break
  time.sleep(15)
 state('prepare-declared-27-trial-frozen-matrix');r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'preparation.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Declare frozen measured-count new-foil grid; no parameter selection',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(c/'prepare-runtime.json',r)
 with _environment({key:r['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--prepare',str(c/'preparation.json')],Path(d['actor']),c/'prepare-process',memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'preparation.lock',cooperative_capture=False)
 write(c/'prepare-result.json',result);assert result['execution']=='completed'and result['all_processes_closed'],'new_foil_preparation_failed'
 def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=c,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('add','--','specification.json','runtime.json','design.json','condition.json');git('commit','-qm','Seal measured-count frozen new-foil request before all 27 observations');write(c/'prepared-condition-commit.json',dict(commit=git('rev-parse','HEAD')))
 state('native-declared-new-foil-evaluation')
 with(c/'evaluation-stdout.log').open('wb')as out,(c/'evaluation-stderr.log').open('wb')as err:
  p=subprocess.run([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--controls',str(c)],cwd=d['actor'],stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,'frozen_new_foil_worker_failed'
 result=json.loads((Path(d['output'])/'terminal.json').read_bytes());assert result['execution']=='completed'and result['validity']=='valid'and result['trials']==27 and result['frozen_model_verified']and result['complete_native_observations']and result['new_foils_excluded_from_calibration']
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='valid',model_revision=result['model_revision'],threshold=result['threshold'],actual_new_foil_counts=result['counts'],complete_audited_trials=27,fixed_model_and_threshold=True,original_target_control_preserved=True,threshold_selected=False,training_performed=False,training_completed=False,independently_heldout_positive_class=False,next_operation='all_pattern_figures_and_comparison_with_old_count_model',scientific_verdict=None));state('completed-frozen-new-foil-evaluation-and-control-comparison')
except BaseException as e:write(c/'orchestration-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 ast.parse(supervisor);(c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 output=b/'jobs'/name;declaration=dict(kind='timelearner_physical_study_preparation',schema_version=1,source_controls=str(source),destination=str(c),inputs=str(b/'jobs'/(name+'-inputs')),output=str(output),run_id='branch-measured-count-M4/frozen-new-foils/windows-s1',study={'protocol':'new_foils'},python_source=str(actor),python_root=head)
 (c/'preparation.json').write_text(json.dumps(declaration,indent=2)+'\n')
 spec=dict(actor=str(actor),source_root=head,sdk_source=original['sdk_source'],native_runtime=str(source/'runtime.json'),source_output=original['output'],output=str(output),accepted_validation=file_record(checks),previous_chain=str(b/'controls/windows-measured-count-physical-export-replay-queue-q1'),supervisor_sha256=file_record(c/'supervisor.py')['sha256'])
 (c/'orchestration.json').write_text(json.dumps(spec,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Queue unchanged measured-count model against declared new foil grid after DATA replay',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2'in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT6H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,queued=True,job=name,controls_commit=commit,source_root=head,task=task,expected_trials=27,new_foils=26,depends_on='windows-measured-count-physical-export-replay-queue-q1',source_DATA_preserved=True,no_new_Train=True,threshold_selection=False,source_model_not_replaced=True,actual_result_not_yet_observed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
