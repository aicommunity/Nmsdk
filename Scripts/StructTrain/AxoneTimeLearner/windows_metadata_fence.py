"""Stop an exact idle metadata process; resume it on every pre-stop refusal."""
import ctypes,json,os,subprocess,sys
from pathlib import Path
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times

def children(pid):
    code='$ProgressPreference="SilentlyContinue";@(Get-CimInstance Win32_Process -Filter "ParentProcessId='+str(pid)+'"|Select-Object ProcessId,ParentProcessId,CreationDate,Name)|ConvertTo-Json -Compress'
    result=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=15)
    if result.returncode:raise RuntimeError('metadata_children_query_failed')
    rows=json.loads(result.stdout or b'[]')
    return [rows]if type(rows)is dict else rows

def fence(pid,creation_filetime,executable,check_documents,*,expected_console=None):
    """The caller pins ownership before calling; the callback runs suspended."""
    if type(pid)is not int or pid<=0:raise ValueError('metadata_pid')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);ntdll=ctypes.WinDLL('ntdll',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    suspend=ntdll.NtSuspendProcess;suspend.argtypes=[api.W.HANDLE];suspend.restype=ctypes.c_long
    resume=ntdll.NtResumeProcess;resume.argtypes=[api.W.HANDLE];resume.restype=ctypes.c_long
    handle=opening(0x101801,False,pid)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    console=None;suspended=False;terminated=False
    try:
        identity=api.identity(handle)
        if identity['creation_filetime']!=creation_filetime or not os.path.samefile(identity['executable'],executable):
            raise ValueError('metadata_process_identity_changed')
        if not api.running(handle):raise ValueError('metadata_process_already_closed')
        if suspend(handle)!=0:raise RuntimeError('metadata_suspend_failed')
        suspended=True
        descendants=children(pid)
        if len(descendants)>1 or any(row['Name'].lower()!='conhost.exe'for row in descendants):
            raise ValueError('metadata_has_worker_child')
        if expected_console is not None and (len(descendants)!=1 or int(descendants[0]['ProcessId'])!=expected_console['pid']):
            raise ValueError('metadata_console_identity_changed')
        console_identity=None
        if descendants:
            row=descendants[0];console=opening(0x101000,False,int(row['ProcessId']))
            if not console:raise ctypes.WinError(ctypes.get_last_error())
            console_identity=api.identity(console)
            expected=Path(os.environ['SystemRoot'])/'System32/conhost.exe'
            if not os.path.samefile(console_identity['executable'],expected)or children(int(row['ProcessId'])):
                raise ValueError('metadata_console_has_unlisted_descendant')
            # CIM's millisecond timestamp corroborates the exact retained handle.
            text=row['CreationDate'];observed=int(text.split('(')[1].split(')')[0])
            if int(console_identity['creation_filetime'])//10000-11644473600000!=observed:
                raise ValueError('metadata_console_identity_changed')
            if expected_console is not None and observed!=expected_console['creation_unix_ms']:
                raise ValueError('metadata_console_identity_changed')
        documents=check_documents()
        if api.identity(handle)!=identity:raise ValueError('metadata_process_identity_changed')
        api.check(api.terminate_process(handle,9002));terminated=True
        if api.wait(handle,10000)!=0:raise RuntimeError('metadata_exit_not_observed')
        times=exited_process_times(api,handle)
        if times['creation_filetime']!=identity['creation_filetime']:raise ValueError('metadata_exit_identity_changed')
        if console and api.wait(console,10000)!=0:raise RuntimeError('metadata_console_not_closed')
        return dict(pid=pid,identity=identity,same_handle_exit_times=times,documents=documents,
            no_worker_children_verified=True,console_identity=console_identity,console_closed_naturally=True,
            console_pid=int(descendants[0]['ProcessId'])if descendants else None,
            same_process_handle_used=True,controlled_exit_code=9002)
    finally:
        if suspended and not terminated:
            if resume(handle)!=0:raise RuntimeError('metadata_resume_failed')
        api.close(handle)
        if console:api.close(console)
