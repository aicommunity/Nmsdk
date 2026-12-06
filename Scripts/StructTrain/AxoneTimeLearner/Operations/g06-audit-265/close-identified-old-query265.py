"""Close only the identified orphaned AX metadata query through its retained handle."""
import ctypes,hashlib,json,socket,sys,time
from pathlib import Path
from ctypes import wintypes as w
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');OUT=C/'own-query265-recovery-01'
EXPECTED_SHA='004a21b0d10ae364bce1452b802218edac65a83b91ae801a55f653eb9e698c1c'
PID=15372;CREATION_MS=1796544357986
IMAGE=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'

class FileTime(ctypes.Structure):_fields_=[('low',w.DWORD),('high',w.DWORD)]
class Memory(ctypes.Structure):
    _fields_=[('length',w.DWORD),('load',w.DWORD)]+[(s,ctypes.c_ulonglong)for s in
        ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
class Counters(ctypes.Structure):
    _fields_=[('cb',w.DWORD),('page_faults',w.DWORD)]+[(s,ctypes.c_size_t)for s in
        ('peak_working_set','working_set','peak_paged_pool','paged_pool','peak_nonpaged_pool','nonpaged_pool','pagefile','peak_pagefile','private_bytes')]
def save(state):(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def main():
    assert not sys.argv[1:]and not OUT.exists()
    receipt=json.loads((C/'own-query265-source-01/identity-before.json').read_bytes())
    assert receipt['pid']==PID and receipt['creation_ms']==CREATION_MS and receipt['executable']==IMAGE
    assert receipt['parent_pid']==13916 and receipt['target_children_observed']==0
    assert receipt['decoded_script_sha256_utf16le']==EXPECTED_SHA
    assert hashlib.sha256(receipt['decoded_script'].encode('utf-16le')).hexdigest()==EXPECTED_SHA
    OUT.mkdir();state=dict(kind='axone_identified_old_metadata_query_cleanup',complete=False,finished=False,
        target_pid=PID,target_creation_ms=CREATION_MS,models_stopped=False,scientific_jobs_changed=False,
        old_query_result_accepted=False,decoded_script_sha256_utf16le=EXPECTED_SHA)
    save(state);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];kernel.OpenProcess.restype=w.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,ctypes.POINTER(w.DWORD)];kernel.QueryFullProcessImageNameW.restype=w.BOOL
    kernel.GetProcessTimes.argtypes=[w.HANDLE,*([ctypes.POINTER(FileTime)]*4)];kernel.GetProcessTimes.restype=w.BOOL
    kernel.TerminateProcess.argtypes=[w.HANDLE,w.UINT];kernel.TerminateProcess.restype=w.BOOL
    kernel.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];kernel.WaitForSingleObject.restype=w.DWORD
    kernel.CloseHandle.argtypes=[w.HANDLE];kernel.CloseHandle.restype=w.BOOL
    kernel.GlobalMemoryStatusEx.argtypes=[ctypes.POINTER(Memory)];kernel.GlobalMemoryStatusEx.restype=w.BOOL
    kernel.K32GetProcessMemoryInfo.argtypes=[w.HANDLE,ctypes.POINTER(Counters),w.DWORD];kernel.K32GetProcessMemoryInfo.restype=w.BOOL
    def physical():
        value=Memory();value.length=ctypes.sizeof(value)
        if not kernel.GlobalMemoryStatusEx(ctypes.byref(value)):raise ctypes.WinError(ctypes.get_last_error())
        return int(value.available_physical)
    handle=None
    try:
        handle=kernel.OpenProcess(0x00100000|0x1000|0x0400|0x0010|0x0001,False,PID)
        if not handle:raise ctypes.WinError(ctypes.get_last_error())
        image=ctypes.create_unicode_buffer(32768);size=w.DWORD(len(image))
        if not kernel.QueryFullProcessImageNameW(handle,0,image,ctypes.byref(size)):raise ctypes.WinError(ctypes.get_last_error())
        times=[FileTime()for _ in range(4)]
        if not kernel.GetProcessTimes(handle,*(ctypes.byref(v)for v in times)):raise ctypes.WinError(ctypes.get_last_error())
        creation=(times[0].high<<32)|times[0].low
        assert image.value.casefold()==IMAGE.casefold()and(creation-116444736000000000)//10000==CREATION_MS
        assert kernel.WaitForSingleObject(handle,0)==258,'identified_query_already_exited'
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        if not kernel.K32GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):raise ctypes.WinError(ctypes.get_last_error())
        state.update(retained_handle_identity_verified=True,executable=image.value,creation_filetime=str(creation),
            query_private_bytes=int(counters.private_bytes),query_working_set_bytes=int(counters.working_set),
            available_physical_bytes_before=physical());save(state)
        if not kernel.TerminateProcess(handle,265):raise ctypes.WinError(ctypes.get_last_error())
        state.update(termination_issued_to_this_handle_only=True);save(state)
        deadline=time.monotonic()+180
        while True:
            result=kernel.WaitForSingleObject(handle,5000)
            if result==0:break
            assert result==258 and time.monotonic()<deadline,'identified_query_exit_not_yet_observed'
        state.update(complete=True,target_process_exit_observed=True,available_physical_bytes_after=physical())
    except Exception:
        import traceback
        state['error']=traceback.format_exc()
    finally:
        if handle:kernel.CloseHandle(handle)
        state['finished']=True;save(state)
    print(json.dumps({k:state.get(k)for k in('complete','finished','target_pid','query_private_bytes','available_physical_bytes_before','available_physical_bytes_after','error')}))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
