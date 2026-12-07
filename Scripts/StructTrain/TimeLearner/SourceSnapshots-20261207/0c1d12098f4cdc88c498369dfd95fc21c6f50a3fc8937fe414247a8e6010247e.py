from pathlib import Path
import ctypes,json,os,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-measured-count-stopped-baseline-k1';o=b/'jobs'/c.name;sys.path.insert(0,str(b/'source-measured-count-native-win-a3'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 out=dict(job=c.name,state=json.loads((c/'state.json').read_bytes()),top_output=[dict(name=p.name,bytes=p.stat().st_size if p.is_file() else None) for p in o.iterdir()] if o.exists() else [])
 for name in ('process','cli-process'):
  p=o/name/'owned-process.json'
  if not p.exists():continue
  v=json.loads(p.read_bytes());api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p];h=k.OpenProcess(0x101000,False,v['pid'])
  if h:
   try:
    actual=api.identity(h);out[name]=dict(pid=v['pid'],same_creation=actual['creation_filetime']==v['creation_filetime'],same_executable=os.path.samefile(actual['executable'],v['executable']),running=api.running(h))
   finally:k.CloseHandle(h)
  else:out[name]=dict(pid=v['pid'],open_error=ctypes.get_last_error())
  for f in ('stdout.log','stderr.log'):
   q=o/name/f
   if q.exists():out[name+'/'+f]=dict(bytes=q.stat().st_size)
 if (o/'native').exists():out['native_files']=[dict(name=p.name,bytes=p.stat().st_size if p.is_file() else None) for p in (o/'native').iterdir()]
 for n in ('orchestration-terminal.json','orchestration-exception.json'):
  if (c/n).exists():out[n]=json.loads((c/n).read_bytes())
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
