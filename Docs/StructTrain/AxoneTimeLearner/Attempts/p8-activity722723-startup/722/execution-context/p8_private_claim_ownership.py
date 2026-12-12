"""Bind a first scientific claim to the current real, already contained owner.

No process creation, termination, membership enumeration or model execution.
The caller has a scoped OwnedWorker; this observes its retained current PID,
creation time, executable, request and actual named Windows Job containment.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys


def need(condition,reason):
    if not condition:raise ValueError('p8_private_claim_owner_'+reason)


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_metadata')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'immutable_metadata')
    return dict(bytes=before.st_size,sha256=sha)


def read(path):
    path=Path(path);need(0<path.stat().st_size<=65536,'small_owner_metadata');return json.loads(path.read_bytes())


def current_owner(directory,entry,limits):
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    need(os.name=='nt','Windows_only');directory=Path(directory);entry=Path(entry)
    identity=read(directory/'owned-process.json');request=read(directory/'request.json')
    need(not (directory/'result.json').exists() and identity['pid']==os.getpid() and identity['suspended_until_limits_applied'] is True and
        identity['job_name']==request['job_name'] and identity['job_name'].startswith('Local\\AxoneWorker-'),
        'current_original_owner_not_closed')
    need(request['entry']==file_record(entry) and request['python']==file_record(Path(sys.executable)) and
        request['arguments']==['--worker'] and request['parent_pid']==os.getppid() and
        all(request[key]==limits[key] for key in ('memory_bytes','maximum_processes','maximum_wall_seconds')),
        'actual_declared_owner_request_and_parent')
    api=_Windows();handle=ctypes.c_void_p(-1);actual=api.identity(handle)
    need(actual['creation_filetime']==identity['creation_filetime'] and
        os.path.samefile(actual['executable'],identity['executable']) and os.path.samefile(actual['executable'],sys.executable),
        'current_actual_kernel_identity')
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenJobObjectW
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
    job=opening(0x0004,False,identity['job_name']);need(bool(job),'actual_named_owner_Job_handle')
    try:
        belongs=api.W.BOOL();api.check(api.in_job(handle,job,ctypes.byref(belongs)));need(bool(belongs.value),'current_process_in_declared_Job')
        observed=api.limits(job)
        need(observed['flags']==8712 and observed['memory_bytes']==limits['memory_bytes'] and
            observed['maximum_processes']==limits['maximum_processes'] and observed['peak_job_memory_bytes']<=limits['memory_bytes'],
            'actual_current_kernel_limits')
    finally:api.close(job)
    return dict(kind='axone_current_owned_coordinator_observation',schema_version=1,identity=identity,
        current_kernel_identity=actual,actual_named_Job_membership=True,kernel_limits=observed,
        request=dict(path=str(directory/'request.json'),**record(directory/'request.json')),
        identity_record=dict(path=str(directory/'owned-process.json'),**record(directory/'owned-process.json')),
        process_created_or_stopped_by_this_function=False,models_executed_by_this_function=False)
