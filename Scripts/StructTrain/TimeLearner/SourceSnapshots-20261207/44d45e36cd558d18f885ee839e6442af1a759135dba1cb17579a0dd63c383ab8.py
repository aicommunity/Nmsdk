from pathlib import Path
import ast,json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-predecessor-win-e1';head='efa727302fe9c28292925a64dc0fb471acd25dec'
 def git(*args,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all')
 sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 accepted=b/'controls/windows-predecessor-preparation-validation-e1/terminal.json';a=json.loads(accepted.read_bytes());assert a['passed']and a['process']['all_processes_closed']and a['validation']['executed_tests']==20 and not a['validation']['skipped']
 source=b/'controls/windows-measured-count-recognition-physical-replay-q1';s=json.loads((source/'specification.json').read_bytes());job=json.loads((Path(s['inputs'])/'job.json').read_bytes());terminal=json.loads((Path(s['output'])/'terminal.json').read_bytes());assert terminal['all_eight_waveforms_and_events_preserved']and terminal['transfer_valid']
 name='windows-measured-count-predecessor-matrix-e1';c=b/'controls'/name;out=b/'jobs'/name;assert not c.exists()and not out.exists();c.mkdir();out.mkdir()
 cases=[]
 for t in job['trials']:
  if t['label']!='foil':continue
  for suffix,policy in (('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')):
   identity='foil-'+str(t['presentation_index'])+'-'+suffix if 'presentation_index'in t else 'foil-'+str(len(cases)//2+1)+'-'+suffix
   cases.append(dict(id=identity,study=dict(protocol='predecessor',predecessor=t['sample_id'],cadence='short',reset_policy=policy)))
 assert len(cases)==len({x['id']for x in cases})==14
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());out=Path(d['output']);base=Path(d['base']);sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage,case=None):
 temp=c/'state.new';temp.write_text(json.dumps(dict(stage=stage,case=case,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n');os.replace(temp,c/'state.json')
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-frozen-new-foils-s1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=20);return json.loads(p.stdout.decode('utf-8-sig'))
def guard():
 assert time.monotonic()-started<36000 and not(c/'cancel.request').exists(),'matrix_budget_or_cancel'
 assert file_record(Path(d['validation_record']['path']))==d['validation_record']and file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']
 assert source_closure(Path(d['sdk_source']))==json.loads(Path(d['native_runtime']).read_bytes())['source_closure']
def prepare(case):
 import shutil
 guard();assert shutil.disk_usage(base).free>8*1024**3
 leaf=c/'cases'/case['id'];leaf.mkdir(parents=True);stage=out/'preparation'/case['id'];stage.mkdir(parents=True)
 declaration=dict(kind='timelearner_physical_study_preparation',schema_version=1,source_controls=d['source_controls'],destination=str(leaf),inputs=str(base/'jobs'/(d['name']+'-'+case['id']+'-inputs')),output=str(base/'jobs'/(d['name']+'-'+case['id'])),run_id=d['name']+'/'+case['id'],study=case['study'],python_source=d['actor'],python_root=d['source_root']);write(stage/'request.json',declaration)
 r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py')
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(stage/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Declare fixed predecessor/reset study before its native calculations',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(stage/'runtime.json',r)
 with _environment({key:r['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--prepare',str(stage/'request.json')],Path(d['actor']),stage/'process',memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=stage/'prepare.lock',cooperative_capture=False)
 write(stage/'process-result.json',result);assert result['execution']=='completed'and result['all_processes_closed'],'case_preparation_not_completed'
 spec=json.loads((leaf/'specification.json').read_bytes());design=json.loads((leaf/'design.json').read_bytes());assert spec['expected_trials']==2 and spec['model_revision']==d['model_revision']and spec['threshold']==d['threshold']and design['target_position']==1
 return dict(**case,controls=str(leaf),output=spec['output'],inputs=spec['inputs'],condition_fingerprint=spec['condition_fingerprint'],job_sha256=spec['job_sha256'],design=design)
try:
 started=time.monotonic();api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 guard();state('waiting-for-previous-27-pattern-task-closure');previous=Path(d['previous_controls'])
 while True:
  guard()
  if(previous/'orchestration-exception.json').exists():raise RuntimeError('previous_scientific_job_failed_no_automatic_retry')
  p=previous/'orchestration-terminal.json'
  if p.exists():
   value=json.loads(p.read_bytes());assert value['execution']=='completed'and value['validity']=='valid'and value['complete_audited_trials']==27 and value['fixed_model_and_threshold']
   t=task()
   if t['state']==3 and t['instances']==0:
    assert t['last_result']==0;prior=json.loads((Path(d['previous_output'])/'process-result.json').read_bytes());assert prior['execution']=='completed'and prior['all_processes_closed']
    write(c/'previous-job-closure.json',dict(task=t,terminal=file_record(p),native_process=file_record(Path(d['previous_output'])/'process-result.json')));break
  time.sleep(15)
 state('preparing-all-fourteen-declared-conditions');prepared=[prepare(case)for case in d['cases']];assert len({x['condition_fingerprint']for x in prepared})==14;write(c/'matrix-manifest.json',dict(cases=prepared,model_revision=d['model_revision'],threshold=d['threshold'],expected_trials=28,training_performed=False,threshold_selected=False))
 def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=c,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('add','--','cases','matrix-manifest.json');git('commit','-qm','Seal all fourteen predecessor/reset conditions before native execution');write(c/'sealed-matrix-commit.json',dict(commit=git('rev-parse','HEAD')))
 results=[]
 for case in prepared:
  guard();state('native-predecessor-evaluation',case['id']);logs=out/'workers'/case['id'];logs.mkdir(parents=True)
  with(logs/'stdout.log').open('wb')as stdout,(logs/'stderr.log').open('wb')as stderr:
   p=subprocess.run([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_physical_study','--controls',case['controls']],cwd=d['actor'],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
  assert p.returncode==0,'native_predecessor_case_failed'
  path=Path(case['output']);v=json.loads((path/'terminal.json').read_bytes());pr=json.loads((path/'process-result.json').read_bytes());assert v['execution']=='completed'and v['validity']=='valid'and v['trials']==2 and v['frozen_model_verified']and v['complete_native_observations']and pr['all_processes_closed']and v['condition_fingerprint']==case['condition_fingerprint']
  results.append(dict(id=case['id'],study=case['study'],terminal=v,source_terminal=file_record(path/'terminal.json')));write(logs/'closed-case.json',results[-1])
 state('checking-paired-first-trials-and-reset-targets');source_spec=json.loads((Path(d['source_controls'])/'specification.json').read_bytes());model=json.loads((Path(source_spec['inputs'])/'model.json').read_bytes());comparisons=[];reset_targets=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for predecessor in d['predecessors']:
   pair={x['study']['reset_policy']:x for x in prepared if x['study']['predecessor']==predecessor};reset=Path(pair['reset_per_trial']['output']);preserve=Path(pair['preserve_neuron_dynamics']['output'])
   a=json.loads((reset/'native/trial-0.json').read_bytes());b=json.loads((preserve/'native/trial-0.json').read_bytes());comparison=compare(a,b);comparisons.append(dict(predecessor=predecessor,kind='identical_first_foil',comparison=comparison));reset_targets.append(json.loads((reset/'native/trial-1.json').read_bytes()))
  for target in reset_targets[1:]:comparisons.append(dict(kind='reset_target_across_predecessors',comparison=compare(reset_targets[0],target)))
 protocol_ok=all(x['comparison']['response_preserved']for x in comparisons)
 write(out/'protocol-comparisons.json',dict(protocol_consistent=protocol_ok,comparisons=comparisons,old_two_second_source_window_not_substituted=True))
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='valid'if protocol_ok else'invalid_config',reason='complete_predecessor_matrix'if protocol_ok else'reset_application_inconsistent',data_validity='valid',protocol_consistency_verified=protocol_ok,results=results,model_revision=d['model_revision'],threshold=d['threshold'],cases=14,trials=28,unique_original_targets=1,unique_original_foils=7,target_exposures=14,independent_trainings=0,threshold_selected=False,training_performed=False,training_completed=False,independently_heldout_patterns=False,next_operation='archive_all_twenty_eight_observations_and_render_all_patterns',scientific_verdict=None));state('completed-predecessor-matrix-and-protocol-checks')
except BaseException as e:write(c/'orchestration-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 ast.parse(supervisor);(c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 declaration=dict(name=name,base=str(b),actor=str(actor),source_root=head,source_controls=str(source),sdk_source=s['sdk_source'],native_runtime=str(source/'runtime.json'),output=str(out),validation_record=file_record(accepted),previous_controls=str(b/'controls/windows-measured-count-frozen-new-foils-s1'),previous_output=str(b/'jobs/windows-measured-count-frozen-new-foils-s1'),model_revision=terminal['model_revision'],threshold=terminal['threshold'],predecessors=[t['sample_id']for t in job['trials']if t['label']=='foil'],cases=cases,supervisor_sha256=file_record(c/'supervisor.py')['sha256'],maximum_whole_attempt_wall_seconds=36000)
 (c/'orchestration.json').write_text(json.dumps(declaration,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Queue fixed predecessor/reset matrix after completed new-foil evaluation',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert'windows-long-threshold-independent-audit-a2'in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT12H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,queued=True,job=name,controls_commit=commit,source_root=head,task=task,cases=14,expected_trials=28,model_revision=terminal['model_revision'],threshold=terminal['threshold'],depends_on='windows-measured-count-frozen-new-foils-s1',preparation_checks_passed=20,no_new_Train=True,no_threshold_selection=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
