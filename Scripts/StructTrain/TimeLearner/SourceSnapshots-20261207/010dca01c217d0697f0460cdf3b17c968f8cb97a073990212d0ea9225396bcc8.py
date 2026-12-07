from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-count-DATA-pipeline-win-a1';head='cc6f271ec37a631994e22b6bf2973afe1e9ce4ea'
 def git(*a,cwd=actor):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*a],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 checks=b/'controls/windows-data-replay-preparation-validation-a1';accepted=json.loads((checks/'terminal.json').read_bytes());assert accepted['passed'] and accepted['validation']['executed_tests']==4 and accepted['process']['all_processes_closed']
 name='windows-measured-count-physical-export-replay-queue-q1';c=b/'controls'/name;assert not c.exists();c.mkdir()
 prior=b/'controls/windows-measured-count-stopped-threshold-k1';original=json.loads((prior/'orchestration.json').read_bytes())
 supervisor=r'''from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(path,value):
 with Path(path).open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
 (c/'state.json').write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n')
def bounded(stage,args,memory_bytes,seconds):
 state(stage);r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'orchestration.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role=stage,windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(c/(stage+'-runtime.json'),r)
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',*args],Path(d['actor']),c/(stage+'-process'),memory_bytes=memory_bytes,maximum_processes=16,maximum_wall_seconds=seconds,lock_file=Path(d['base'])/'locks/worker.lock',cooperative_capture=False)
 write(c/(stage+'-result.json'),result);assert result['execution']=='completed' and result['all_processes_closed'],stage+'_not_completed'
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-stopped-threshold-k1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,check=True);return json.loads(p.stdout.decode('utf-8-sig'))
def worker(stage,control):
 state(stage)
 with (c/(stage+'-stdout.log')).open('wb') as out,(c/(stage+'-stderr.log')).open('wb') as err:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(control/'worker.py'),'--controls',str(control)],cwd=d['actor'],stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,stage+'_worker_failed'
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256'] and file_record(Path(d['accepted_preparer_validation']['path']))==d['accepted_preparer_validation']
 source=Path(d['source_controls']);start=time.monotonic();state('waiting-for-actual-threshold-confirmation-and-full-audit')
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('DATA_queue_cancelled_without_stopping_source')
  if time.monotonic()-start>10800:raise TimeoutError('source_calibration_not_ready_within_wait_budget')
  if (source/'orchestration-exception.json').exists():raise RuntimeError('source_calibration_failed_original_preserved')
  p=source/'orchestration-terminal.json'
  if p.exists():
   terminal=json.loads(p.read_bytes())
   if terminal.get('calibration')=='nonseparable':
    write(c/'terminal.json',dict(execution='completed',validity='valid',skipped='no_explicit_native_threshold_candidate',source_terminal=file_record(p),model_or_threshold_not_invented=True,scientific_verdict=None));raise SystemExit(0)
   assert terminal['execution']=='completed' and terminal['full_actual_evaluation_audit_complete']
   t=task()
   if t['state']==3 and t['instances']==0:
    assert t['last_result']==0
    audit=source/'independent-audit.json';a=json.loads(audit.read_bytes());assert a['complete_source_history_audited'] and a['native_evidence']['frozen_model_verified'] and a['native_evidence']['metrics']['validity']=='valid' and len(a['native_evidence']['metrics']['trials'])==8
    mem=api.Memory();mem.length=C.sizeof(mem);api.check(api.memory_status(C.byref(mem)))
    if mem.available_physical>17*1024**3:
     write(c/'source-closure.json',dict(task=t,terminal=file_record(p),audit=file_record(audit),available_physical_bytes=int(mem.available_physical)));break
  time.sleep(15)
 base=Path(d['base']);export=base/'controls/windows-measured-count-recognition-physical-export-q1';replay=base/'controls/windows-measured-count-recognition-physical-replay-q1'
 assert not export.exists() and not replay.exists();export.mkdir();replay.mkdir()
 export_inputs=base/'jobs/windows-measured-count-recognition-physical-export-q1-inputs';export_output=base/'jobs/windows-measured-count-recognition-physical-export-q1'
 bounded('prepare-export',['-m','Scripts.StructTrain.TimeLearner.prepared_physical_export','--controls',str(source),'--destination',str(export),'--inputs',str(export_inputs),'--output',str(export_output),'--run-id','branch-measured-count-M4/physical-export/windows-q1','--python-source',d['actor']],16*1024**3,3600)
 spec_path=export/'specification.json';spec=json.loads(spec_path.read_bytes());assert Path(spec['lock_file'])==base/'locks/worker.lock'
 spec.update(memory_bytes=16*1024**3,maximum_wall_seconds=7200);spec_path.write_text(json.dumps(spec,indent=2)+'\n')
 write(c/'export-admission.json',dict(prepared_specification=file_record(spec_path),memory_bytes=spec['memory_bytes'],maximum_wall_seconds=spec['maximum_wall_seconds'],shared_worker_lock=spec['lock_file'],source_complete_history_preserved=True))
 worker('native-physical-export',export)
 e=json.loads((export_output/'terminal.json').read_bytes());assert e['native_process_completed'] and e['physical_roundtrip_verified']
 replay_inputs=base/'jobs/windows-measured-count-recognition-physical-replay-q1-inputs';replay_output=base/'jobs/windows-measured-count-recognition-physical-replay-q1'
 declaration=dict(kind='timelearner_physical_replay_preparation',schema_version=1,source_controls=str(source),export_controls=str(export),source_audit=str(source/'independent-audit.json'),destination=str(replay),inputs=str(replay_inputs),output=str(replay_output),run_id='branch-measured-count-M4/physical-DATA-replay/windows-q1',python_source=d['actor'],python_root=d['source_root'])
 write(c/'replay-preparation.json',declaration)
 bounded('prepare-replay',['-m','Scripts.StructTrain.TimeLearner.prepared_physical_replay','--prepare-specification',str(c/'replay-preparation.json')],4*1024**3,1800)
 p=replay/'specification.json';spec=json.loads(p.read_bytes());spec.update(memory_bytes=4*1024**3,maximum_wall_seconds=7200,maximum_output_bytes=2*1024**3);p.write_text(json.dumps(spec,indent=2)+'\n');write(c/'replay-admission.json',dict(prepared_specification=file_record(p),memory_bytes=spec['memory_bytes'],maximum_wall_seconds=spec['maximum_wall_seconds'],maximum_output_bytes=spec['maximum_output_bytes']))
 worker('native-eight-pattern-DATA-replay',replay)
 result=json.loads((replay_output/'terminal.json').read_bytes());assert result['transfer_valid'] and result['all_eight_waveforms_and_events_preserved'] and len(result['rows'])==8
 write(c/'terminal.json',dict(execution='completed',validity='valid',physical_export_complete=True,all_eight_DATA_waveforms_and_events_preserved=True,model_revision=result['model_revision'],threshold=result['threshold'],counts=result['counts'],physical_model=str(export_output/'native/model.json'),physical_model_data_bytes=(export_output/'native/model.json').stat().st_size,source_calibration_audit=file_record(source/'independent-audit.json'),replay_terminal=file_record(replay_output/'terminal.json'),next_operation='frozen_new_foil_order_ITI_probes_and_all_pattern_figures',training_completed=False,independently_heldout_evaluation=False,scientific_verdict=None));state('completed-physical-model-and-verified-DATA-replay')
except SystemExit:raise
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
'''
 (c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 d=dict(base=str(b),actor=str(actor),source_root=head,source_controls=str(prior),sdk_source=original['sdk_source'],native_runtime=original['native_runtime'],accepted_preparer_validation=file_record(checks/'terminal.json'),supervisor_sha256=file_record(c/'supervisor.py')['sha256'])
 (c/'orchestration.json').write_text(json.dumps(d,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Queue complete physical export and verified DATA replay after actual calibration audit',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT10H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0
 task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,queued=True,job=name,controls_commit=commit,source_root=head,task=task,preparer_actual_fixture_tests_passed=4,depends_on=prior.name,stages=['complete physical export preparation','native physical export and import audit','production DATA replay preparation','native eight-pattern replay and exact waveform/event comparison'],no_new_Train=True,all_model_stages_use_shared_worker_lock=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
