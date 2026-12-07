from pathlib import Path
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
