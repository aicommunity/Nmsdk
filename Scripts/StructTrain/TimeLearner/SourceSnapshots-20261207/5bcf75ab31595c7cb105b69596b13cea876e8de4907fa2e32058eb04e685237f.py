import ctypes as C,json,os,base64,re
from ctypes import wintypes as W
k=C.WinDLL('kernel32',use_last_error=True);ps=C.WinDLL('psapi',use_last_error=True);nt=C.WinDLL('ntdll')
class Counters(C.Structure):
 _fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(n,C.c_size_t) for n in ('peak_working','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]
class Unicode(C.Structure):_fields_=[('length',W.USHORT),('maximum',W.USHORT),('buffer',C.c_void_p)]
openp=k.OpenProcess;openp.argtypes=[W.DWORD,W.BOOL,W.DWORD];openp.restype=W.HANDLE
close=k.CloseHandle;close.argtypes=[W.HANDLE]
query=k.QueryFullProcessImageNameW;query.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
getmem=ps.GetProcessMemoryInfo;getmem.argtypes=[W.HANDLE,C.POINTER(Counters),W.DWORD]
getcmd=nt.NtQueryInformationProcess;getcmd.argtypes=[W.HANDLE,W.ULONG,C.c_void_p,W.ULONG,C.POINTER(W.ULONG)];getcmd.restype=C.c_long
gettime=k.GetProcessTimes;gettime.argtypes=[W.HANDLE,C.POINTER(W.FILETIME),C.POINTER(W.FILETIME),C.POINTER(W.FILETIME),C.POINTER(W.FILETIME)]
expected={13280:('134394756520853842','timelearner-windows-frozen-data-python8-readback-20261118-a2.ps1'),12164:('134394758648426742','timelearner-windows-frozen-data-python8-logonly-20261118-a2.ps1')}
terminate=k.TerminateProcess;terminate.argtypes=[W.HANDLE,W.UINT];terminate.restype=W.BOOL
wait=k.WaitForSingleObject;wait.argtypes=[W.HANDLE,W.DWORD];wait.restype=W.DWORD
stopped=[]
for pid,(creation,script) in expected.items():
 h=openp(0x1000|0x10|0x1|0x100000,False,pid)
 if not h:raise RuntimeError('owned_observer_not_open:'+str(pid))
 try:
  times=[W.FILETIME() for _ in range(4)];assert gettime(h,*[C.byref(v) for v in times]);actual=str((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime);assert actual==creation,'PID_reused'
  path=C.create_unicode_buffer(32768);length=W.DWORD(len(path));assert query(h,0,path,C.byref(length)) and path.value.lower().endswith('powershell.exe')
  size=W.ULONG();getcmd(h,60,None,0,C.byref(size));assert 0<size.value<1024**2;buf=C.create_string_buffer(size.value);assert getcmd(h,60,buf,len(buf),C.byref(size))>=0;u=C.cast(buf,C.POINTER(Unicode)).contents;assert C.addressof(buf)<=int(u.buffer or 0) and int(u.buffer)+u.length<=C.addressof(buf)+len(buf);text=C.wstring_at(u.buffer,u.length//2)
  for token in re.findall(r'[A-Za-z0-9+/=]{80,}',text):
   try:text+=' '+base64.b64decode(token,validate=True).decode('utf-16le')
   except Exception:pass
  assert script in text,'observer_command_identity_changed';assert terminate(h,1460);assert wait(h,10000)==0;stopped.append(dict(pid=pid,creation_filetime=creation,script=script,terminated_owned_metadata_only=True))
 finally:close(h)
print(json.dumps(dict(stopped=stopped,native_calculations_stopped=False)))
