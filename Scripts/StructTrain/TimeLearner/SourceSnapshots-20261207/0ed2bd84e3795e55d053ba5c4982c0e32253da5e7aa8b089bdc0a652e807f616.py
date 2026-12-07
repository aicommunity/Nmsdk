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
a=(W.DWORD*16384)();needed=W.DWORD();assert ps.EnumProcesses(a,C.sizeof(a),C.byref(needed));rows=[]
for pid in a[:needed.value//4]:
 h=openp(0x1000|0x10,False,pid)
 if not h:continue
 try:
  path=C.create_unicode_buffer(32768);length=W.DWORD(len(path));m=Counters();m.cb=C.sizeof(m)
  if not query(h,0,path,C.byref(length)) or not getmem(h,C.byref(m),C.sizeof(m)):continue
  name=path.value.rsplit('\\',1)[-1];row=dict(pid=pid,name=name,working_bytes=m.working,private_bytes=m.private)
  if name.lower() in ('powershell.exe','pwsh.exe','python.exe','cmd.exe'):
   size=W.ULONG();getcmd(h,60,None,0,C.byref(size));command=''
   if 0<size.value<1024**2:
    buf=C.create_string_buffer(size.value)
    if getcmd(h,60,buf,len(buf),C.byref(size))>=0:
     u=C.cast(buf,C.POINTER(Unicode)).contents
     if C.addressof(buf)<=int(u.buffer or 0) and int(u.buffer)+u.length<=C.addressof(buf)+len(buf):command=C.wstring_at(u.buffer,u.length//2)
   text=command
   for token in re.findall(r'[A-Za-z0-9+/=]{80,}',command):
    try:text+=' '+base64.b64decode(token,validate=True).decode('utf-16le')
    except Exception:pass
   known=('timelearner-windows-frozen-data-python8-readback-20261118-a2.ps1','timelearner-windows-frozen-data-python8-logonly-20261118-a2.ps1');row['owned_observation_scripts']=[v for v in known if v in text]
   times=[W.FILETIME() for _ in range(4)]
   if gettime(h,*[C.byref(v) for v in times]):row['creation_filetime']=str((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime)
  rows.append(row)
 finally:close(h)
print(json.dumps(dict(top_memory=sorted(rows,key=lambda v:v['working_bytes'],reverse=True)[:15],owned_observers=[r for r in rows if r.get('owned_observation_scripts')])))
