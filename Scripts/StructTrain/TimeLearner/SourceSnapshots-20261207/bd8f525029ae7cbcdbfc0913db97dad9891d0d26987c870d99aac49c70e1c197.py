from pathlib import Path
import ctypes as C,ctypes.wintypes as W,json,os,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');p=b/'jobs/windows-count-recognition-physical-replay-a1/process/owned-process.json';v=json.loads(p.read_bytes());sys.path.insert(0,str(b/'source-stopped-count-baseline-win-a1'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.CloseHandle.argtypes=[W.HANDLE]
 h=k.OpenProcess(0x101410,False,v['pid']);assert h,'owned_native_not_open'
 try:
  api=_Windows();mem=api.Memory();mem.length=C.sizeof(mem);api.check(api.memory_status(C.byref(mem)));identity=api.identity(h);assert identity['creation_filetime']==v['creation_filetime'] and os.path.samefile(identity['executable'],v['executable'])
  values=[W.FILETIME() for i in range(4)];k.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)];api.check(k.GetProcessTimes(h,*(C.byref(a) for a in values)))
  ticks=lambda a:(a.dwHighDateTime<<32)|a.dwLowDateTime
  class M(C.Structure):_fields_=[('cb',W.DWORD),('PageFaultCount',W.DWORD),('PeakWorkingSetSize',C.c_size_t),('WorkingSetSize',C.c_size_t),('QuotaPeakPagedPoolUsage',C.c_size_t),('QuotaPagedPoolUsage',C.c_size_t),('QuotaPeakNonPagedPoolUsage',C.c_size_t),('QuotaNonPagedPoolUsage',C.c_size_t),('PagefileUsage',C.c_size_t),('PeakPagefileUsage',C.c_size_t)]
  m=M();m.cb=C.sizeof(m);ps=C.WinDLL('psapi');ps.GetProcessMemoryInfo.argtypes=[W.HANDLE,C.POINTER(M),W.DWORD];api.check(ps.GetProcessMemoryInfo(h,C.byref(m),m.cb))
  print(json.dumps(dict(available_physical_bytes=int(mem.available_physical),pid=v['pid'],same_owner=True,running=api.running(h),cpu_kernel_seconds=ticks(values[2])/1e7,cpu_user_seconds=ticks(values[3])/1e7,working_set_bytes=m.WorkingSetSize,committed_bytes=m.PagefileUsage,peak_committed_bytes=m.PeakPagefileUsage)))
 finally:k.CloseHandle(h)
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
