from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-frozen-study-win-a1';head='30e07bb4a0e753e1b88fb72bd8009e270ffdf973';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 checks=b/'controls/windows-frozen-study-preparation-validation-a1/terminal.json';accepted=json.loads(checks.read_bytes());assert accepted['passed'] and accepted['process']['all_processes_closed'] and accepted['validation']['executed_tests']==6 and not accepted['validation']['failures'] and not accepted['validation']['errors'] and not accepted['validation']['skipped']
 source=b/'controls/windows-count-recognition-physical-replay-a1';original=json.loads((source/'specification.json').read_bytes());closed=json.loads((Path(original['output'])/'terminal.json').read_bytes());assert closed['all_eight_waveforms_and_events_preserved'] and closed['transfer_valid']
 name='windows-count-frozen-new-foils-a1';c=b/'controls'/name;assert not c.exists();c.mkdir()
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment

def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):(c/'state.json').write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n')
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-native-sdk-build-a1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20,check=True);return json.loads(p.stdout.decode('utf-8-sig'))
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256'] and file_record(Path(d['accepted_validation']['path']))==d['accepted_validation']
 state('prepare-declared-27-trial-frozen-matrix');r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'preparation.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Declare frozen count new-foil grid from audited DATA; no model execution during preparation',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(c/'prepare-runtime.json',r)
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--prepare',str(c/'preparation.json')],Path(d['actor']),c/'prepare-process',memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'preparation.lock',cooperative_capture=False)
 write(c/'prepare-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'],'new_foil_preparation_failed'
 def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=c,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('add','--','specification.json','runtime.json','design.json','condition.json');git('commit','-qm','Seal actual frozen new-foil condition and 27-trial request before execution');write(c/'prepared-condition-commit.json',dict(commit=git('rev-parse','HEAD')))
 start=time.monotonic();state('waiting-for-owned-SDK-build-closure-before-scientific-evaluation')
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('queued_new_foil_cancelled_without_stopping_build')
  if time.monotonic()-start>10800:raise TimeoutError('SDK_build_closure_wait_budget')
  t=task()
  if t['state']==3 and t['instances']==0:
   build=Path(d['wait_build']);p=build/'build-result.json'
   if p.exists():
    build_result=json.loads(p.read_bytes());assert build_result['all_processes_closed'],'prior_SDK_processes_not_closed'
    path=Path(d['kernel_auditor']);assert file_record(path)==d['kernel_auditor_record']
    helper=importlib.util.spec_from_file_location('new_foil_build_closure_guard',path);m=importlib.util.module_from_spec(helper);helper.loader.exec_module(m)
    proof=m.verify_original_kernel(json.loads((build/'build-process/owned-process.json').read_bytes()))
    write(c/'previous-build-closure.json',dict(task=t,raw_result=file_record(p),kernel=proof,original_build_outcome_not_reclassified=True));break
   if (build/'terminal.json').exists() and not (build/'build-process/owned-process.json').exists():
    write(c/'previous-build-closure.json',dict(task=t,no_native_build_dispatched=True,original_terminal=file_record(build/'terminal.json'),scientific_old_runtime_unchanged=True));break
  time.sleep(15)
 state('native-declared-new-foil-evaluation')
 with (c/'evaluation-stdout.log').open('wb') as out,(c/'evaluation-stderr.log').open('wb') as err:
  p=subprocess.run([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--controls',str(c)],cwd=d['actor'],stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,'frozen_new_foil_worker_failed'
 result=json.loads((Path(d['output'])/'terminal.json').read_bytes());assert result['execution']=='completed' and result['validity']=='valid' and result['trials']==27 and result['frozen_model_verified'] and result['complete_native_observations'] and result['new_foils_excluded_from_calibration']
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='valid',model_revision=result['model_revision'],threshold=result['threshold'],actual_new_foil_counts=result['counts'],complete_audited_trials=27,fixed_model_and_threshold=True,original_target_control_preserved=True,threshold_selected=False,training_performed=False,training_completed=False,independently_heldout_positive_class=False,next_operation='all_pattern_figures_then_order_and_cadence_matrix',scientific_verdict=None));state('completed-frozen-new-foil-evaluation-and-control-comparison')
except BaseException as e:write(c/'orchestration-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 (c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 output=b/'jobs'/name;declaration=dict(kind='timelearner_physical_study_preparation',schema_version=1,source_controls=str(source),destination=str(c),inputs=str(b/'jobs'/(name+'-inputs')),output=str(output),run_id='branch-count-M4/frozen-new-foils/windows-a1',study={'protocol':'new_foils'},python_source=str(actor),python_root=head)
 (c/'preparation.json').write_text(json.dumps(declaration,indent=2)+'\n')
 auditor=b/'source-measured-count-native-win-a1/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py'
 spec=dict(actor=str(actor),source_root=head,sdk_source=original['sdk_source'],native_runtime=str(source/'runtime.json'),output=str(output),accepted_validation=file_record(checks),wait_build=str(b/'jobs/windows-measured-count-native-sdk-build-a1'),kernel_auditor=str(auditor),kernel_auditor_record=file_record(auditor),supervisor_sha256=file_record(c/'supervisor.py')['sha256'])
 (c/'orchestration.json').write_text(json.dumps(spec,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Queue declared new-foil study of verified count DATA with fixed threshold',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT6H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,source_root=head,task=task,expected_trials=27,source_DATA_preserved=True,no_new_Train=True,threshold_frozen=closed['threshold'],model_revision=closed['model_revision'],waits_only_for_resource_build_closure=True,failed_closed_build_does_not_invalidate_old_scientific_runtime=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
