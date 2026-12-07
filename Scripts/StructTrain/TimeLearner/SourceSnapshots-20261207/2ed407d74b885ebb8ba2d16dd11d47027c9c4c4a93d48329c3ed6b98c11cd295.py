from pathlib import Path
import ctypes as C,ctypes.wintypes as W,datetime,json,subprocess
c=Path('C:/Projects/TimeLearnerWorker/controls/cap8-readonly-audit16-dx11');r={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':10676,'files':{}}
k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.CloseHandle.argtypes=[W.HANDLE];k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)];k.GetExitCodeProcess.argtypes=[W.HANDLE,C.POINTER(W.DWORD)];k.GetProcessTimes.argtypes=[W.HANDLE,*[C.POINTER(W.FILETIME)]*4]
h=k.OpenProcess(0x1000,False,10676)
if h:
 try:
  size=W.DWORD(32768);name=C.create_unicode_buffer(size.value);assert k.QueryFullProcessImageNameW(h,0,name,C.byref(size));exit=W.DWORD();assert k.GetExitCodeProcess(h,C.byref(exit));a,b,d,e=[W.FILETIME()for _ in range(4)];assert k.GetProcessTimes(h,*[C.byref(v)for v in(a,b,d,e)]);r['kernel_process']=dict(executable=name.value,creation_filetime=str((a.dwHighDateTime<<32)|a.dwLowDateTime),exit_code=exit.value,live=exit.value==259)
 finally:k.CloseHandle(h)
else:r['open_process_error']=C.get_last_error()
for n in ['owner.json','terminal.json','exception.json','audit-process-result.json']:
 p=c/n
 if p.is_file():r['files'][n]=json.loads(p.read_bytes())
for n in ['supervisor.stdout','supervisor.stderr']:
 p=c/n
 if p.is_file():r[n]=p.read_text(errors='replace')[-6000:]
print(json.dumps(r))
