from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(n,v):
 with (c/n).open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
 (c/'state.json').write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n')
def bounded(stage,args,seconds):
 state(stage);r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');assert source_closure(Path(d['sdk_source']))==r['source_closure']
 r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'orchestration.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role=stage,windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write(stage+'-runtime.json',r)
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',*args],Path(d['actor']),c/(stage+'-process'),memory_bytes=16*1024**3,maximum_processes=16,maximum_wall_seconds=seconds,lock_file=Path(d['base'])/'locks/worker.lock',cooperative_capture=False)
 write(stage+'-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'],stage+'_not_completed'
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-stopped-baseline-k1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,check=True);return json.loads(p.stdout.decode('utf-8-sig'))
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256'] and file_record(c/'prepare.py')['sha256']==d['preparer_sha256']
 prior=Path(d['baseline_controls']);start=time.monotonic();state('waiting-for-baseline-task-and-full-independent-audit')
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('calibration_queue_cancelled_without_stopping_other_jobs')
  if time.monotonic()-start>10800:raise TimeoutError('baseline_not_ready_within_declared_wait')
  if (prior/'orchestration-exception.json').exists():raise RuntimeError('baseline_failed_original_failure_preserved')
  terminal=prior/'orchestration-terminal.json'
  if terminal.exists():
   value=json.loads(terminal.read_bytes());assert value['execution']=='completed' and value['full_evaluation_audit_complete']
   t=task()
   if t['state']==3 and t['instances']==0:
    assert t['last_result']==0
    audit=prior/'independent-audit.json';a=json.loads(audit.read_bytes());assert a['complete_source_history_audited'] and a['native_evidence']['metrics']['validity']=='valid' and len(a['native_evidence']['metrics']['trials'])==8 and a['source_model_revision']==d['source_model_revision']
    memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
    if memory.available_physical>17*1024**3:
     write('baseline-closure.json',dict(task=t,terminal=file_record(terminal),audit=file_record(audit),available_physical_bytes=int(memory.available_physical)));break
  time.sleep(15)
 bounded('prepare',[str(c/'prepare.py'),str(c)],3600)
 proposal=json.loads((c/'preparation-result.json').read_bytes())
 if proposal.get('calibration')=='nonseparable':
  write('orchestration-terminal.json',dict(execution='completed',validity='valid',calibration='nonseparable',actual_confirmation_performed=False,reason=proposal['criterion'],training_completed=False,scientific_verdict=None));state('completed-without-target-preserving-gap');raise SystemExit(0)
 specification=json.loads((c/'specification.json').read_bytes());assert Path(specification['lock_file'])==Path(d['base'])/'locks/worker.lock','threshold_shared_worker_lock_lost'
 assert proposal['complete_source_history_preserved'] and proposal['actual_threshold_confirmation_required'] and proposal['protocol']=='historical_same_matrix'
 state('actual-eight-pattern-threshold-confirmation')
 with (c/'executor-stdout.log').open('wb') as stdout,(c/'executor-stderr.log').open('wb') as stderr:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(c/'worker.py'),'--controls',str(c)],cwd=d['actor'],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 assert p.returncode==0,'threshold_confirmation_executor_failed'
 bounded('audit',['-m','Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic','--controls',str(c),'--output',str(c/'independent-audit.json')],7200)
 a=json.loads((c/'independent-audit.json').read_bytes());assert a['kind']=='timelearner_prepared_diagnostic_independent_audit' and a['protocol']=='historical_same_matrix' and a['complete_source_history_audited']
 write('orchestration-terminal.json',dict(execution='completed',validity='valid',source_root=d['source_root'],source_model_revision=d['source_model_revision'],selected_threshold=proposal['threshold'],actual_counts=a['native_evidence']['metrics']['pooled_counts'],report_family_response_requirement_met=a['report_family_response_requirement_met'],full_actual_evaluation_audit_complete=True,protocol='historical_same_matrix',training_completed=False,independently_heldout_evaluation=False,next_operation='physical_DATA_export_replay_and_all_pattern_figures',scientific_verdict=None));state('completed-actual-threshold-confirmation-and-audit')
except SystemExit:raise
except BaseException as e:
 write('orchestration-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
