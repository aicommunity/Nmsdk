"""Wait for compiler helpers, then let OwnedWorker close our console hosts.

A conhost belonging to the current Job can depend on this very Python worker.
It must not be required to exit before its client does. The enclosing
OwnedWorker still has to attest natural closure of the ENTIRE Job.
"""
import ctypes
import json
import os
from pathlib import Path
import time
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def wait_nonconsole_auxiliaries(timeout_seconds=900, observation_path=None):
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    open_process=kernel.OpenProcess
    open_process.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    open_process.restype=ctypes.c_void_p
    expected=Path(os.environ['SystemRoot'])/'System32/conhost.exe'
    deadline=time.monotonic()+timeout_seconds;consoles={};observed={};other=[]
    while True:
        try:
            pids=windows.pids(None)
            if os.getpid() not in pids:raise RuntimeError('own_worker_missing_from_current_job')
            other=[]
            for pid in pids:
                if pid==os.getpid():continue
                handle=open_process(0x1000|0x100000,False,pid)
                if not handle:
                    if pid not in windows.pids(None):continue
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    try:identity=windows.identity(handle)
                    except OSError:
                        if windows.wait(handle,0)==0:continue
                        raise
                    if os.path.samefile(identity['executable'],expected):
                        consoles[pid]=dict(pid=pid,**identity)
                    else:
                        row=dict(pid=pid,**identity);other.append(row)
                        observed[(pid,identity['creation_filetime'])]=row
                finally:windows.close(handle)
            if not other:
                return dict(all_nonconsole_auxiliaries_closed_naturally=True,
                    console_hosts_deferred_to_enclosing_owned_worker=list(consoles.values()),
                    observed_nonconsole_auxiliary_identities=list(observed.values()),
                    entire_job_closure_still_required=True,processes_terminated_by_this_helper=False)
        except EvidenceError as error:
            if 'incomplete_windows_job_membership' not in str(error):raise
        if time.monotonic()>=deadline:
            if observation_path is not None:
                document=dict(kind='axone_compiler_auxiliary_wait_expired',worker_pid=os.getpid(),
                    observed_nonconsole_auxiliary_identities=list(observed.values()),
                    last_nonconsole_auxiliaries=other,console_hosts_deferred_to_enclosing_owned_worker=list(consoles.values()),
                    identities_captured_from_retained_process_handles=True,processes_terminated_by_this_helper=False)
                with Path(observation_path).open('x',encoding='utf-8',newline='\n') as stream:
                    json.dump(document,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
            raise RuntimeError('compiler_nonconsole_auxiliary_natural_exit_wait_expired')
        time.sleep(.1)
