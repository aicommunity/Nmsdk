"""Bounded byte transport and actual closed-actor checks, without execution.

Helpers preserve closed negative outcomes and expose missing evidence. They
never start/stop a model, release a claim or infer closure from a polling timeout.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

MIB=1024**2


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_closed_transport_'+reason)


def read(path,maximum=8*MIB):
    path=Path(path);need(path.is_file() and 0<path.stat().st_size<=maximum,'bounded_metadata')
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file');return dict(bytes=before.st_size,sha256=sha)


def ref(path):return dict(path=str(path),**record(path))


def save(path,value,maximum=8*MIB):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=maximum,'bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def wait_owner(primary,expected,seconds):
    """Retain the specific producer handle while waiting for its closed receipt."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    primary=Path(primary);identity=read(primary/'owned-job/owned-process.json')
    need(identity['pid']==expected['pid'] and identity['creation_filetime']==expected['creation_filetime'] and
        identity['job_name']==expected['job'],'same_declared_owner_before_wait')
    owner=primary/'owner.json';deadline=time.monotonic()+seconds
    if owner.is_file():
        closed=read(owner);need(closed['all_processes_closed'] is True,'existing_owner_not_closed')
        return dict(closed_receipt_already_present=True,identity=identity,no_execution_performed=True)
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    handle=opening(0x1000|0x100000,False,identity['pid'])
    if not handle:
        # A receipt may become visible between opening and this check. A
        # missing handle without one remains unknown, never restart authority.
        if owner.is_file() and read(owner)['all_processes_closed'] is True:
            return dict(closed_receipt_arrived_during_open=True,identity=identity,no_execution_performed=True)
        raise ValueError('p8_peer_closed_transport_expected_owner_handle_missing_without_closed_receipt')
    first_signal=None
    try:
        actual=windows.identity(handle);need(actual['creation_filetime']==identity['creation_filetime'],'PID_reused')
        initial_status=windows.wait(handle,0);need(initial_status in (0,258),'actual_owner_handle_state')
        while True:
            if owner.is_file():
                try:closed=read(owner)
                except (OSError,ValueError,json.JSONDecodeError):closed=None
                if closed is not None and closed['all_processes_closed'] is True:
                    return dict(initial_status=initial_status,actual_identity=actual,identity=identity,
                        closed_receipt_observed=True,no_execution_performed=True)
            need(time.monotonic()<deadline,'wait_budget_exhausted_without_restart_authority')
            status=windows.wait(handle,1000);need(status in (0,258),'actual_owner_wait_state')
            if status==0:
                if first_signal is None:first_signal=time.monotonic()
                need(time.monotonic()-first_signal<120,'producer_exited_but_coordinator_closure_receipt_missing')
                time.sleep(.25)
    finally:windows.close(handle)


def closed_actor(directory,expected,limits):
    directory=Path(directory);closed,identity,request=[read(directory/n) for n in ('result.json','owned-process.json','request.json')]
    need(closed['kind'] in ('axone_windows_owned_worker_result','timelearner_windows_process_result') and
        closed['all_processes_closed'] is True and identity['pid']==expected['pid'] and
        identity['creation_filetime']==closed['process_times']['creation_filetime']==expected['creation_filetime'] and
        int(closed['process_times']['exit_filetime'])>int(expected['creation_filetime']) and
        identity['job_name']==request['job_name']==closed['job_name']==expected['job'] and
        identity['suspended_until_limits_applied'] is True,'actual_closed_bound_actor')
    need(request['memory_bytes']==limits['memory_bytes'] and request['maximum_processes']==limits['maximum_processes'] and
        request['maximum_wall_seconds']==limits['maximum_wall_seconds'],'exact_request_budget')
    kernel={}
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(directory/name);need(value['flags']==8712 and value['memory_bytes']==limits['memory_bytes'] and
            value['maximum_processes']==limits['maximum_processes'],'actual_kernel_limits');kernel[name]=value
    return dict(result=closed,identity=identity,request=request,kernel=kernel,natural_success=natural(closed),
        reported_peak_within_budget=all(v['peak_job_memory_bytes']<=limits['memory_bytes'] for v in kernel.values()))


def inventory(root,maximum_bytes,maximum_files):
    root=Path(root);need(root.is_dir() and not root.is_symlink() and not root.is_junction(),'private_directory')
    rows={};total=0
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink() and not path.is_junction(),'no_reparse_member')
        if not path.is_file():continue
        value=record(path);rows[path.relative_to(root).as_posix()]=value;total+=value['bytes']
        need(total<=maximum_bytes and len(rows)<=maximum_files,'full_inventory_budget')
    need(rows,'nonempty_inventory');return rows,total


def copy_new(source,target,expected):
    source,target=Path(source),Path(target);need(record(source)==expected,'source_bytes_before_copy')
    target.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as src,target.open('xb') as dest:
        shutil.copyfileobj(src,dest,MIB);dest.flush();os.fsync(dest.fileno())
    need(record(source)==record(target)==expected,'exact_immutable_copy')
