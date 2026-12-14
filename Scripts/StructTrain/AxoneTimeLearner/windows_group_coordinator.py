"""Run the declared worker count under one durable host reservation.

No native/scientific dispatch is admitted by this module. The scientific
adapter must still preserve claims, per-condition quotas, runtime provenance,
and the native physical-trace qualification before using this backend.
"""
from __future__ import annotations
import ctypes as C
from functools import lru_cache
from pathlib import Path
import shutil
import time

from Scripts.StructTrain.TimeLearner.runtime import file_record
from windows_owned_worker import OwnedWorker
from windows_group_reservation import load, need, write


class _MemoryCounters(C.Structure):
    # POINTER types are cached by ctypes. Defining this class inside the
    # polling function permanently retained one new type on every sample.
    _fields_ = [('size',C.c_uint32),('page_faults',C.c_uint32)]+[
        (n,C.c_size_t) for n in ('peak_working_set','working_set','peak_paged_pool','paged_pool',
            'peak_nonpaged_pool','nonpaged_pool','pagefile','peak_pagefile','private_usage')]


@lru_cache(maxsize=1)
def _process_memory_query():
    need(C.sizeof(_MemoryCounters) == 80, 'group_coordinator_memory_abi')
    kernel = C.WinDLL('kernel32',use_last_error=True); current = kernel.GetCurrentProcess
    current.restype = C.c_void_p; current.argtypes = []
    getter = C.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    getter.restype = C.c_int; getter.argtypes = [C.c_void_p,C.POINTER(_MemoryCounters),C.c_uint32]
    return current, getter


def private_commit_bytes(api):
    current, getter = _process_memory_query()
    values = _MemoryCounters(); values.size = C.sizeof(values)
    api.check(getter(current(),C.byref(values),values.size)); return int(values.private_usage)


class GroupRun:
    def __init__(self, reservation, workers, reserved_output_bytes, *, before_workers=None):
        need(reservation.lock is not None, 'group_coordinator_host_lock_required')
        self.reservation = reservation; self.workers = {}; self.results = {}; self.finished = False
        self.stop_reason = None; self.peak_output_bytes = 0; self.peak_coordinator_private_bytes = 0
        need(private_commit_bytes(reservation.api) <= reservation.capability['coordinator_memory_bytes'],
             'group_coordinator_memory_before_start')
        self.manifest = reservation.begin(workers,reserved_output_bytes)
        self.directory = reservation.directory/'groups'/self.manifest['group_id']
        try:
            need(before_workers is None or callable(before_workers), 'group_coordinator_preflight_callback')
            if before_workers is not None: before_workers(reservation,self.manifest)
            for worker in self.manifest['workers']:
                need(file_record(Path(worker['python']['path'])) == {
                    'path':worker['python']['path'],'size':worker['python']['bytes'],'sha256':worker['python']['sha256']} and
                    file_record(Path(worker['entry']['path'])) == {
                    'path':worker['entry']['path'],'size':worker['entry']['bytes'],'sha256':worker['entry']['sha256']},
                    'group_coordinator_entry_changed_before_start')
                case_id = worker['case_id']
                self.workers[case_id] = OwnedWorker(python=worker['python']['path'],entry=worker['entry']['path'],
                    arguments=worker['arguments'],output=worker['output'],memory_bytes=worker['memory_bytes'],
                    maximum_processes=worker['maximum_processes'],maximum_wall_seconds=worker['maximum_wall_seconds'],
                    job_name=worker['job_name'],before_resume=lambda binding,case=case_id:
                        reservation.register_before_resume(self.manifest['group_id'],case,binding))
        except BaseException as error:
            self.stop_reason = 'worker_start_failed:'+str(error)
            self.cancel()
            raise

    def _guard(self):
        current = private_commit_bytes(self.reservation.api)
        self.peak_coordinator_private_bytes = max(self.peak_coordinator_private_bytes,current)
        total = sum(p.stat().st_size for p in self.directory.rglob('*') if p.is_file())
        self.peak_output_bytes = max(self.peak_output_bytes,total)
        if current > self.reservation.capability['coordinator_memory_bytes']:
            self.stop_reason = self.stop_reason or 'coordinator_private_commit_threshold'
        if total > self.manifest['reserved_output_bytes']:
            self.stop_reason = self.stop_reason or 'group_output_quantity_threshold'
        if shutil.disk_usage(self.directory).free < self.reservation.capability['minimum_free_disk_bytes']:
            self.stop_reason = self.stop_reason or 'group_free_disk_threshold'

    def poll(self):
        if self.finished:
            return self.result
        self._guard()
        for case_id, worker in self.workers.items():
            value = worker.cancel() if self.stop_reason else worker.poll()
            if value is not None: self.results[case_id] = value
        if len(self.results) == len(self.manifest['workers']):
            return self._finish()
        return None

    def wait(self):
        while True:
            result = self.poll()
            if result is not None: return result
            time.sleep(.025)

    def cancel(self, case_id=None):
        if self.finished:
            return self.result
        if case_id is not None:
            need(case_id in self.workers, 'group_coordinator_unknown_case')
            self.results[case_id] = self.workers[case_id].cancel()
            return self.results[case_id]
        self.stop_reason = self.stop_reason or 'group_cancelled'
        for key, worker in self.workers.items(): self.results[key] = worker.cancel()
        for worker in self.manifest['workers']:
            if worker['case_id'] not in self.results:
                path = Path(worker['output']); path.mkdir(exist_ok=True)
                if (path/'result.json').exists(): value = load(path/'result.json')
                else:
                    value = {'kind':'axone_windows_group_unstarted_slot','schema_version':1,'job_name':worker['job_name'],
                             'execution':'not_started','all_processes_closed':True,'validity':'not_executed'}
                    write(path/'result.json',value)
                self.results[worker['case_id']] = value
        return self._finish()

    def _finish(self):
        need(all(v['all_processes_closed'] is True for v in self.results.values()),
             'group_coordinator_some_worker_closure_unknown')
        report = {'kind':'axone_windows_group_run_result','schema_version':1,'group_id':self.manifest['group_id'],
            'all_owned_worker_jobs_closed':True,'workers':self.results,'stop_reason':self.stop_reason,
            'peak_polled_output_bytes':self.peak_output_bytes,'peak_polled_coordinator_private_bytes':self.peak_coordinator_private_bytes,
            'coordinator_memory_semantics':'polled_private_commit_not_atomic','output_limit_semantics':'polled_not_atomic',
            'all_workers_completed':all(v['execution'] == 'completed' and v['validity'] == 'valid' for v in self.results.values()),
            'scientific_execution_authorized':False,'scientific_verdict':None}
        write(self.directory/'run-result.json',report)
        closure = self.reservation.close(self.manifest['group_id'],self.results)
        self.finished = True; self.result = {**report,'reservation_closure':closure}
        return self.result

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if not self.finished: self.cancel()
