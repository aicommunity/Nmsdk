from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,os,shutil,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());base=Path(d['base']);sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.prepared_count_training import run
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
 p=c/'state.new';p.write_text(json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n');os.replace(p,c/'state.json')
def guard():
 assert not(c/'cancel.request').exists()and time.monotonic()-started<d['maximum_whole_attempt_wall_seconds'],'whole_attempt_cancel_or_budget'
 assert all(file_record(Path(r['path']))==r for r in d['bound_files']),'sealed_input_changed'
 assert source_closure(Path(d['sdk']))==read(c/'runtime.json')['source_closure'],'fixed_sdk_changed'
def task():
 text="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-predecessor-matrix-e1');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20,check=True);return json.loads(r.stdout.decode('utf-8-sig'))
try:
 started=time.monotonic();api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 helper_path=base/'source-measured-count-native-win-a2/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py';module=importlib.util.spec_from_file_location('two_sweep_kernel_verification',helper_path);helper=importlib.util.module_from_spec(module);module.loader.exec_module(helper)
 previous=Path(d['previous_controls']);state('waiting-for-predecessor-matrix-and-kernel-closure')
 while True:
  guard();assert time.monotonic()-started<10800,'predecessor_wait_budget_exhausted'
  assert not(previous/'orchestration-exception.json').exists(),'predecessor_matrix_failed_no_new_Train'
  p=previous/'orchestration-terminal.json'
  if p.exists():
   terminal=read(p);assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['cases']==14 and terminal['trials']==28 and terminal['protocol_consistency_verified'],'predecessor_protocol_not_accepted_no_new_Train'
   observed=task()
   if observed['state']==3 and observed['instances']==0:
    assert observed['last_result']==0;matrix=read(previous/'matrix-manifest.json');assert len(matrix['cases'])==14;checks=[]
    for case in matrix['cases']:
     leaf=Path(case['output']);process=read(leaf/'process-result.json');assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured';kernel=helper.verify_original_kernel(read(leaf/'process/owned-process.json'));checks.append(dict(case=case['id'],process=file_record(leaf/'process-result.json'),kernel=kernel))
    write(c/'previous-matrix-closure.json',dict(task=observed,terminal=file_record(p),closed_native_cases=checks,all_fourteen_native_groups_closed=True,scientific_verdict=None));break
  time.sleep(20)
 guard();assert d['maximum_whole_attempt_wall_seconds']-(time.monotonic()-started)>82200,'insufficient_remaining_Train_attempt_budget'
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>=18*1024**3,'native_Train_memory_headroom';assert shutil.disk_usage(base).free>=26*1024**3,'native_Train_disk_headroom'
 write(c/'resource-admission.json',dict(available_physical_bytes=int(memory.available_physical),free_disk_bytes=shutil.disk_usage(base).free,native_memory_bytes=16*1024**3,maximum_output_bytes=16*1024**3,min_free_disk_bytes=10*1024**3,whole_attempt_seconds=d['maximum_whole_attempt_wall_seconds'],native_wall_seconds=79200,scientific_verdict=None));state('preflight-and-new-cold-two-sweep-Train')
 run(c);guard();terminal=read(Path(d['output'])/'terminal.json');assert terminal['execution']=='completed'and terminal['full_primary_audit_complete']is False
 write(c/'orchestration-terminal.json',dict(execution='completed',validity='pending_full_primary_audit',training_outcome=terminal['training_outcome'],completed_boundary=terminal['completed_boundary'],full_primary_audit_complete=False,classification_complete=False,condition_fingerprint=d['condition_fingerprint'],maximum_sweeps=2,maximum_probes=320,not_warm_continuation=True,scientific_verdict=None));state('closed-new-Train-needs-full-primary-audit-and-recognition')
except BaseException as error:write(c/'orchestration-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),no_automatic_retry=True,scientific_verdict=None));raise
