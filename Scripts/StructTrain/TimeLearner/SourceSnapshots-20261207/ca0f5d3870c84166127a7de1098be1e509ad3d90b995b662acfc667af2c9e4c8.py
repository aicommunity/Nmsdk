from pathlib import Path
import ctypes,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-recognition-physical-replay-a1';r=b/'jobs'/c.name;out=dict(controls=str(c));sys.path.insert(0,str(b/'source-windows-physical-replay-a1'));sys.dont_write_bytecode=True
 for base,prefix,names in [(c,'controller/',('terminal.json','exception.json','process-result.json')),(r,'tests/',('terminal.json','exception.json','process-result.json','native/execution.json'))]:
  for n in names:
   p=base/n
   if p.exists():
    v=json.loads(p.read_bytes());out[prefix+n]=v if isinstance(v,list) else {k:x for k,x in v.items() if k in ('kind','execution','reason','traceback','returncode','wall_seconds','all_processes_closed','actual_windows_checks_passed','physical_roundtrip_verified','counts','rows','transfer_valid','all_eight_waveforms_and_events_preserved','native_process_completed','model_revision','model_sha256','source_package_sha256','sha256','runtime_provenance','executed','expected_test_ids','skipped','failures','errors','source_clean_after','assertions_passed')}
 owner_path=r/'process/owned-process.json'
 if owner_path.exists():
  from Scripts.StructTrain.TimeLearner.windows_process import _Windows
  owner=json.loads(owner_path.read_bytes());api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p];h=k.OpenProcess(0x101000,False,owner['pid'])
  if h:
   try:
    ident=api.identity(h);out['owned_process']=dict(pid=owner['pid'],same_creation=ident['creation_filetime']==owner['creation_filetime'],same_executable=os.path.samefile(ident['executable'],owner['executable']),running=api.running(h))
   finally:k.CloseHandle(h)
  else:out['owned_process']=dict(pid=owner['pid'],open_error=ctypes.get_last_error())
 p=r/'process/stderr.log'
 if p.exists():
  with p.open('rb') as f:f.seek(max(0,p.stat().st_size-2500));out['test_log_tail']=f.read().decode(errors='replace')
 command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-windows-recognition-physical-replay-a1');$a=@();foreach($i in $t.GetInstances(0)){$a+=@{instance=$i.InstanceGuid;engine_pid=$i.EnginePID;state=$i.State}};@{state=$t.State;last_result=$t.LastTaskResult;instances=$a}|ConvertTo-Json -Depth 4 -Compress";p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15);out['task']=json.loads(p.stdout.decode('utf-8-sig')) if p.returncode==0 else dict(query_rc=p.returncode);out['native_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in (r/'native').glob('*') if p.is_file()];print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
