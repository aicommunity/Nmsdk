"""Read-only binding of the existing525 actors and one additional .15 lane.

No process enumeration, creation, termination, Job mutation or old lock access.
The monitor only requests cancellation of its own declared Native gate.
"""
import ctypes
import os
from pathlib import Path
import socket

from p8_peer_closed_transport import read,record,ref,closed_actor

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIB=1024**3
LANE=dict(owner_lock=str(D/'Locks/p8-n15-cohost-owner.lock'),
    native_lock=str(D/'Locks/p8-n15-cohost-native.lock'),maximum_new_scientific_owners=1,
    existing_scientific_slot_budget_bytes=8*GIB,new_scientific_slot_budget_bytes=8*GIB,
    minimum_available_before_start_bytes=12*GIB,minimum_available_during_run_bytes=2*GIB,
    original525_locks_or_limits_modified=False,other_processes_terminated=False)


def need(condition,reason):
    if not condition:raise ValueError('p8_server15_cohost_'+reason)


def memory_status():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','authorized_server15')
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'actual_memory')
    need(0<=value.available_physical<=value.total_physical,'valid_memory_observation')
    return dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,
        logical_processors=os.cpu_count())


def actor(directory,expected,limits):
    """Query exactly one retained identity and its named Job; never list PIDs."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    directory=Path(directory);identity=read(directory/'owned-process.json',65536);request=read(directory/'request.json',65536)
    need(identity['pid']==expected['pid'] and identity['creation_filetime']==expected['creation_filetime'] and
        identity['job_name']==request['job_name']==expected['job'] and identity['suspended_until_limits_applied'] is True,
        'specific_original_identity')
    need(all(request[k]==limits[k] for k in ('memory_bytes','maximum_processes','maximum_wall_seconds')),'original_declared_limits')
    if (directory/'result.json').is_file():
        value=closed_actor(directory,expected,limits)
        return dict(state='closed',identity=identity,result=ref(directory/'result.json'),limits=limits,
            closed_Job_attested=True,Native_replayed=False)
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    handle=opening(0x1000|0x100000,False,identity['pid']);need(bool(handle),'specific_original_process_handle')
    job=None
    try:
        observed=api.identity(handle);status=api.wait(handle,0)
        need(observed['creation_filetime']==identity['creation_filetime'] and
            os.path.samefile(observed['executable'],identity['executable']) and status in (0,258),'original_kernel_identity')
        opening_job=kernel.OpenJobObjectW;opening_job.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening_job.restype=ctypes.c_void_p
        job=opening_job(0x0004,False,identity['job_name']);need(bool(job),'original_named_Job_query_handle')
        belongs=api.W.BOOL();api.check(api.in_job(handle,job,ctypes.byref(belongs)));need(bool(belongs.value),'original_process_in_declared_Job')
        actual=api.limits(job)
        need(actual['flags']==8712 and actual['memory_bytes']==limits['memory_bytes'] and
            actual['maximum_processes']==limits['maximum_processes'] and actual['peak_job_memory_bytes']<=limits['memory_bytes'],
            'actual_original_kernel_limits')
        return dict(state='running' if status==258 else 'main_signalled_closure_receipt_pending',identity=identity,
            actual_kernel_identity=observed,named_Job_membership=True,kernel_limits=actual,limits=limits,
            request=ref(directory/'request.json'),identity_record=ref(directory/'owned-process.json'),
            closed_Job_attested=False,Native_replayed=False)
    finally:
        if job:api.close(job)
        api.close(handle)


ORIGINALS=[dict(directory=str(C/'p8-evaluation525-native-job-01'),
    identity=dict(pid=15796,creation_filetime='134414036739645376',job='Local\\AxoneWorker-70e4f97f-4797-410e-928b-397d1d482682'),
    limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)),
    dict(directory=str(D/'NativeChecks/p8-evaluation525-span25-r01-seq-01/native-gate/process'),
    identity=dict(pid=11484,creation_filetime='134414038362443504',job='Local\\TimeLearner-e87b0270-0bc5-4166-b51c-5fff80f37403'),
    limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600))]


def snapshot(*,require_start_memory=True):
    memory=memory_status();need(memory['total_physical_bytes']>=30*GIB,'physical_capacity_for_two_scientific_slots')
    if require_start_memory:need(memory['available_physical_bytes']>=LANE['minimum_available_before_start_bytes'],'start_memory_headroom')
    observations=[actor(row['directory'],row['identity'],row['limits']) for row in ORIGINALS]
    return dict(complete=True,node='AQUA3060',lane=dict(LANE),memory=memory,original525_actors=observations,
        old_scientific_slot_budget_counted_even_if_closed=True,own_new_Native_allowed_by_this_function=False,
        source_runtime_provenance_attested_by_this_function=False,other_processes_enumerated_or_modified=False)


class MemoryGuard:
    """Decorate qualified524's file guard; its backend closes only its own Job."""
    def __init__(self,base,*,memory_provider=memory_status):
        self.base=base;self.memory_provider=memory_provider;self.latest=None;self.samples=0;self.minimum_seen=None
        self.cancel=base.cancel;self.wall_ownership=base.wall_ownership

    def preflight(self):
        output=self.base.preflight();self.latest=self.memory_provider()
        need(self.latest['available_physical_bytes']>=LANE['minimum_available_before_start_bytes'],'guard_start_memory_headroom')
        return dict(output=output,memory=self.latest,lane=dict(LANE))

    def __call__(self,sample):
        previous=self.base.last_scan;self.base(sample)
        if self.base.first_stop is not None or previous==self.base.last_scan:return
        self.latest=self.memory_provider();self.samples+=1;available=self.latest['available_physical_bytes']
        self.minimum_seen=available if self.minimum_seen is None else min(self.minimum_seen,available)
        if available<LANE['minimum_available_during_run_bytes']:
            self.base._stop('minimum_available_physical_memory',dict(self.latest,
                minimum_available_physical_bytes=LANE['minimum_available_during_run_bytes']),sample)

    def report(self):
        return dict(self.base.report(),cohost_memory_guard=dict(samples=self.samples,latest=self.latest,
            minimum_observed_available_bytes=self.minimum_seen,lane=dict(LANE),
            actual_OS_provider=self.memory_provider is memory_status,only_own_cancel_file_written=True,
            process_termination_performed_by_this_guard=False))
