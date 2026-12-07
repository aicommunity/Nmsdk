from pathlib import Path
import ast,json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-delay-candidate-native-win-av3';head='a303fbacb42e860a6298944151f0674ff447dda3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 checks=b/'controls/windows-frozen-study-preparation-validation-a1/terminal.json';accepted=json.loads(checks.read_bytes());assert accepted['passed']and accepted['process']['all_processes_closed']and accepted['validation']['executed_tests']==6 and not accepted['validation']['failures']and not accepted['validation']['errors']and not accepted['validation']['skipped']
 source=b/'controls/windows-measured-count-recognition-physical-replay-q1';original=json.loads((source/'specification.json').read_bytes())
 name='windows-branch-matched-duration-holdout-av9';c=b/'controls'/name;assert not c.exists();c.mkdir()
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
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-delay-candidate-native-sdk-build-av3');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20,check=True);return json.loads(p.stdout.decode('utf-8-sig'))
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']and file_record(Path(d['accepted_validation']['path']))==d['accepted_validation']
 state('waiting-for-exact-private-build-whole-process-closure');chain=Path(d['previous_chain']);begun=time.monotonic()
 while True:
  if(c/'cancel.request').exists():raise RuntimeError('new_foil_queue_cancelled')
  if time.monotonic()-begun>10800:raise TimeoutError('private_build_not_closed_within_wait_budget')
  p=chain/'build-result.json'
  if p.exists():
   previous=json.loads(p.read_bytes());t=task()
   if previous['all_processes_closed'] and t['state']==3 and t['instances']==0:
    process=Path(d['source_output'])/'process-result.json';q=json.loads(process.read_bytes());assert q['execution']=='completed'and q['all_processes_closed']and q['runtime_provenance']=='loaded_files_captured'
    prior=json.loads((Path(d['source_output'])/'terminal.json').read_bytes());assert prior['model_revision']=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970'and prior['threshold']==0.0858575482028458 and prior['all_eight_waveforms_and_events_preserved']
    write(c/'previous-build-closure-and-frozen-source.json',dict(build_task=t,build_process=file_record(p),build_execution=previous['execution'],source_native_process=file_record(process),source_model_revision=prior['model_revision'],threshold=prior['threshold'],source_counts=prior['counts'],new_build_not_used_for_this_scientific_evaluation=True));break
  time.sleep(15)
 state('prepare-predeclared-eight-trial-matched-duration-negative-holdout');r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'preparation.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Declare fixed Branch matched-duration negative holdout; no training or threshold selection',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(c/'prepare-runtime.json',r)
 with _environment({key:r['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--prepare',str(c/'preparation.json')],Path(d['actor']),c/'prepare-process',memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'preparation.lock',cooperative_capture=False)
 write(c/'prepare-result.json',result);assert result['execution']=='completed'and result['all_processes_closed'],'new_foil_preparation_failed'
 def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=c,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('add','--','specification.json','runtime.json','design.json','condition.json');git('commit','-qm','Seal predeclared Branch heldout eight-trial conditions before all observations');write(c/'prepared-condition-commit.json',dict(commit=git('rev-parse','HEAD')))
 state('native-declared-new-foil-evaluation')
 with(c/'evaluation-stdout.log').open('wb')as out,(c/'evaluation-stderr.log').open('wb')as err:
  p=subprocess.run([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--controls',str(c)],cwd=d['actor'],stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,'frozen_new_foil_worker_failed'
 result=json.loads((Path(d['output'])/'terminal.json').read_bytes());assert result['execution']=='completed'and result['validity']=='valid'and result['trials']==8 and result['frozen_model_verified']and result['complete_native_observations']and result['new_foils_excluded_from_calibration']
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='valid',model_revision=result['model_revision'],threshold=result['threshold'],actual_new_foil_counts=result['counts'],complete_audited_trials=8,fixed_model_and_threshold=True,original_target_control_preserved=True,threshold_selected=False,training_performed=False,training_completed=False,independently_heldout_positive_class=False,next_operation='all_eight_pattern_figures_and_cross_family_comparison',scientific_verdict=None));state('completed-frozen-new-foil-evaluation-and-control-comparison')
except BaseException as e:write(c/'orchestration-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 ast.parse(supervisor);(c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 output=b/'jobs'/name;declaration=dict(kind='timelearner_physical_study_preparation',schema_version=1,source_controls=str(source),destination=str(c),inputs=str(b/'jobs'/(name+'-inputs')),output=str(output),run_id='branch-M4/frozen-matched-duration/windows-av9',study={'protocol':'heldout_matched_duration','protocol_document':json.loads((actor/'Scripts/StructTrain/TimeLearner/protocols/M4-matched-duration-holdout-20261123.json').read_bytes())},python_source=str(actor),python_root=head)
 (c/'preparation.json').write_text(json.dumps(declaration,indent=2)+'\n')
 spec=dict(actor=str(actor),source_root=head,sdk_source=original['sdk_source'],native_runtime=str(source/'runtime.json'),source_output=original['output'],output=str(output),accepted_validation=file_record(checks),previous_chain=str(b/'jobs/windows-delay-candidate-native-sdk-build-av3'),supervisor_sha256=file_record(c/'supervisor.py')['sha256'])
 (c/'orchestration.json').write_text(json.dumps(spec,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 (c/'.gitignore').write_text('*.log\nstate.json\nowner.json\nprepare-process/\nprepare-runtime.json\nprepare-result.json\nprevious-build-closure-and-frozen-source.json\nprepared-condition-commit.json\norchestration-terminal.json\norchestration-exception.json\ndispatch.json\ncontrols.bundle\n')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Queue fixed Branch model on seven predeclared matched-duration negatives after build closure',cwd=c);commit=git('rev-parse','HEAD',cwd=c);git('bundle','create',str(c/'controls.bundle'),'--all',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2'in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT6H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,queued=True,job=name,controls_commit=commit,source_root=head,task=task,expected_trials=8,new_foils=7,depends_on='windows-delay-candidate-native-sdk-build-av3 whole group closure only',native_SDK=original['sdk_source'],new_candidate_build_not_used=True,source_model_revision='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970',threshold=0.0858575482028458,protocol_sha256='510c96b0d61f5e42e8f6cc599c706fe994cebf7cd3d0eaa0f4b26e702672ef0e',controls_bundle=file_record(c/'controls.bundle'),controls_bundle_base64=__import__('base64').b64encode((c/'controls.bundle').read_bytes()).decode(),source_DATA_preserved=True,no_new_Train=True,threshold_selection=False,source_model_not_replaced=True,actual_result_not_yet_observed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
