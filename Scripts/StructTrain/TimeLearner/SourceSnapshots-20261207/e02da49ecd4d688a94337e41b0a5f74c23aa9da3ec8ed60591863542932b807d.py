from pathlib import Path
import ctypes,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-branch-count-m4-a3';r=b/'jobs'/c.name;out=dict(controls=str(c),output_exists=r.exists());sys.path.insert(0,str(b/'source-count-training-a2'));sys.dont_write_bytecode=True
 for n in ('preflight-accepted.json','terminal.json','exception.json','preflight/process-result.json','preflight/audit.json','factor-preflight/process-result.json','factor-preflight/audit.json','train/process-result.json','train/native/execution.json'):
  p=r/n
  if p.exists():
   v=json.loads(p.read_bytes());out[n]={k:x for k,x in v.items() if k in ('kind','execution','validity','reason','traceback','returncode','wall_seconds','all_processes_closed','runtime_provenance','job_sha256','native_execution_sha256','model_revision','normalization','effective_initial_model_checked','initial_model_revision','initial_nodes','factor_control_nodes','factor_control_synapses','full_primary_audit_pending','training_started','training_outcome','completed_boundary','package_path','full_primary_audit_complete','training_certificate_verified','reference_probes','observed_probes','model_ticks')}
 for phase in ('preflight','factor-preflight','train'):
  p=r/phase/'process/owned-process.json'
  if not p.exists():continue
  from Scripts.StructTrain.TimeLearner.windows_process import _Windows
  owner=json.loads(p.read_bytes());api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];kernel.OpenProcess.restype=ctypes.c_void_p;kernel.CloseHandle.argtypes=[ctypes.c_void_p];h=kernel.OpenProcess(0x101000,False,owner['pid'])
  if h:
   try:
    identity=api.identity(h);out[phase+'_owned_process']=dict(pid=owner['pid'],same_creation=identity['creation_filetime']==owner['creation_filetime'],same_executable=os.path.samefile(identity['executable'],owner['executable']),running=api.running(h))
   finally:kernel.CloseHandle(h)
  else:out[phase+'_owned_process']=dict(pid=owner['pid'],open_error=ctypes.get_last_error())
 for p in (c/'controller.stderr.log',c/'controller.stdout.log'):
  if p.exists():
   with p.open('rb') as f:f.seek(max(0,p.stat().st_size-3000));out[p.name]=f.read().decode(errors='replace')
 ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-branch-count-m4-a3');$a=@();foreach($i in $t.GetInstances(0)){$a+=@{instance=$i.InstanceGuid;engine_pid=$i.EnginePID;state=$i.State}};@{state=$t.State;last_result=$t.LastTaskResult;instances=$a}|ConvertTo-Json -Depth 4 -Compress"
 result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15)
 out['task']=json.loads(result.stdout.decode('utf-8-sig')) if result.returncode==0 else dict(query_returncode=result.returncode)
 out['train_native_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in sorted((r/'train/native').glob('*')) if p.is_file()][:20]
 out['raw_trial_files_present']=len(list((r/'train/native').glob('raw-trial-*.json')))
 out['primary_packet_prefix_counts']={prefix:len(list((r/'train/native').glob(prefix+'*.json'))) for prefix in ('raw-trial-','train_stopped_trial_','train_state_trial_')}
 out['model_package_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in (r/'train/native').glob('train_*state.json')]
 out['summary_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in (r/'train/native').glob('train_*summary.json')]
 out['file_presence_is_not_a_training_or_process_verdict']=True
 from datetime import datetime, timezone
 owner=json.loads((r/'train/process/owned-process.json').read_bytes())
 created=int(owner['creation_filetime'])/10000000-11644473600
 out['train_created_utc']=datetime.fromtimestamp(created,timezone.utc).isoformat()
 out['observed_utc']=datetime.now(timezone.utc).isoformat()
 out['train_elapsed_wall_seconds']=datetime.now(timezone.utc).timestamp()-created
 import shutil
 out['disk_free_bytes']=shutil.disk_usage(b).free
 print(json.dumps(out))
except BaseException as error:print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc())))
