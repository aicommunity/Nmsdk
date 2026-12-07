from pathlib import Path
import ctypes,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-long-threshold-independent-audit-a2';out=dict(controls=str(c),files=[dict(path=p.relative_to(c).as_posix(),bytes=p.stat().st_size) for p in c.rglob('*') if p.is_file() and '.git' not in p.parts]);p=c/'process/owned-process.json'
 if p.exists():
  owner=json.loads(p.read_bytes());sys.path.insert(0,str(b/'source-json-transport-a1'));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.windows_process import _Windows
  api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p];handle=k.OpenProcess(0x101000,False,owner['pid'])
  if handle:
   try:
    identity=api.identity(handle);out['owned_process']=dict(pid=owner['pid'],same_creation=identity['creation_filetime']==owner['creation_filetime'],same_executable=os.path.samefile(identity['executable'],owner['executable']),running=api.running(handle),job_name=owner['job_name'])
   finally:k.CloseHandle(handle)
  else:out['owned_process']=dict(pid=owner['pid'],open_error=ctypes.get_last_error())
 for n in ('stderr.log','stdout.log','process/stderr.log'):
  p=c/n
  if p.exists():
   with p.open('rb') as s:s.seek(max(0,p.stat().st_size-4000));out[n]=s.read().decode(errors='replace')
 command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-windows-long-threshold-independent-audit-a2');$a=@();foreach($i in $t.GetInstances(0)){$a+=@{instance=$i.InstanceGuid;engine_pid=$i.EnginePID;state=$i.State}};@{state=$t.State;last_result=$t.LastTaskResult;instances=$a}|ConvertTo-Json -Depth 4 -Compress";r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);out['task']=json.loads(r.stdout.decode('utf-8-sig')) if r.returncode==0 else dict(query_rc=r.returncode);print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
