"""Durable whole-group reservations under one Windows host byte lock.

Reservations do not expire. Normal release and explicit recovery both query
the exact declared kernel jobs. This layer has no scientific admission API.
"""
from __future__ import annotations
import ctypes as C
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import uuid

from Scripts.StructTrain.TimeLearner.windows_process import _Windows, require_no_group_reservation


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def load(path):
    return json.loads(Path(path).read_bytes())


def record(path):
    raw = Path(path).read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def write(path, value, *, replace=False):
    path = Path(path)
    if not replace:
        with path.open('xb') as stream:
            stream.write(encoded(value)); stream.flush(); os.fsync(stream.fileno())
    else:
        temporary = path.with_name('.'+uuid.uuid4().hex+'.tmp')
        write(temporary,value); os.replace(temporary,path)


def private(path):
    path = Path(path).absolute()
    need(path == path.resolve(), 'group_registry_path_alias')
    for ancestor in (path,*path.parents):
        need(not ancestor.is_symlink() and not ancestor.is_junction(), 'group_registry_path_reparse')
    return path


class GroupReservation:
    @classmethod
    def create(cls, directory, lock_file, *, disk_capacity_bytes, memory_capacity_bytes,
               coordinator_memory_bytes, minimum_free_memory_bytes, minimum_free_disk_bytes,maximum_workers=3,
               local_control_root=None):
        need(os.name == 'nt', 'group_registry_windows_required')
        directory = private(directory); lock_file = private(lock_file)
        if local_control_root is None:
            location=directory.drive.upper()=='E:' and lock_file.drive.upper()=='E:'
        else:
            control=private(local_control_root).resolve(strict=True)
            location=(control==Path(r'C:\Projects\nmsdk-axone-control') and control.drive.upper()=='C:' and
                directory.is_relative_to(control) and lock_file.is_relative_to(control) and
                directory.drive.upper()==lock_file.drive.upper()=='C:')
        need(not directory.exists() and location and
             len(str(directory)) <= 160,
             'group_registry_fresh_data_volume_required')
        quantities = dict(disk_capacity_bytes=disk_capacity_bytes,memory_capacity_bytes=memory_capacity_bytes,
            coordinator_memory_bytes=coordinator_memory_bytes,minimum_free_memory_bytes=minimum_free_memory_bytes,
            minimum_free_disk_bytes=minimum_free_disk_bytes)
        need(all(type(v) is int and 0 < v <= 2**63-1 for v in quantities.values()), 'group_registry_quantities')
        need(type(maximum_workers) is int and 1<=maximum_workers<=10,'group_registry_maximum_workers')
        directory.mkdir(parents=True); (directory/'groups').mkdir()
        capability = {'kind':'axone_windows_group_capability','schema_version':2,'pool_id':str(uuid.uuid4()),
            'maximum_workers':maximum_workers,
            'directory':str(directory),'lock_file':str(lock_file),**quantities,
            'scope':'whole_worker_group_and_its_private_output_directory',
            'coordinator_limit_semantics':'polled_private_commit_not_atomic',
            'disk_limit_semantics':'declared_quantity_and_polled_output_not_preallocated_space'}
        write(directory/'capability.json',capability)
        write(directory/'ledger.json',{'capability_sha256':record(directory/'capability.json')['sha256'],'allocations':[]})
        return cls(directory)

    def __init__(self, directory, *, allow_recovery=False):
        need(os.name == 'nt', 'group_registry_windows_required')
        self.directory = private(directory).resolve(strict=True)
        self.capability = load(self.directory/'capability.json')
        need(self.capability['kind'] == 'axone_windows_group_capability' and
             type(self.capability['schema_version']) is int and
             self.capability['schema_version'] in (1,2) and self.capability['directory'] == str(self.directory),
             'group_registry_capability')
        self.maximum_workers=3 if self.capability['schema_version']==1 else self.capability.get('maximum_workers')
        need(type(self.maximum_workers) is int and 1<=self.maximum_workers<=10,'group_registry_maximum_workers')
        self.lock_file = private(self.capability['lock_file']); self.guard = self.lock_file.with_name(self.lock_file.name+'.group-active.json')
        self.allow_recovery = allow_recovery; self.lock = None; self.api = _Windows()
        kernel = C.WinDLL('kernel32',use_last_error=True)
        self.open_process = kernel.OpenProcess; self.open_process.restype = self.api.W.HANDLE
        self.open_process.argtypes = [self.api.W.DWORD,self.api.W.BOOL,self.api.W.DWORD]
        self.open_job = kernel.OpenJobObjectW; self.open_job.restype = self.api.W.HANDLE
        self.open_job.argtypes = [self.api.W.DWORD,self.api.W.BOOL,self.api.W.LPCWSTR]

    def __enter__(self):
        import msvcrt
        self.lock_file.parent.mkdir(parents=True,exist_ok=True)
        self.lock = self.lock_file.open('a+b'); self.lock.seek(0)
        if self.lock_file.stat().st_size == 0: self.lock.write(b'0'); self.lock.flush(); self.lock.seek(0)
        try:
            msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
            self.owner = self.identity(os.getpid())
            self._ledger()
            if not self.allow_recovery:
                require_no_group_reservation(self.lock_file)
                need(not any(a['state'] == 'held' for a in self._ledger()['allocations']), 'group_registry_unresolved_allocation')
        except BaseException:
            self.lock.close(); self.lock = None; raise
        return self

    def __exit__(self, *_):
        import msvcrt
        if self.lock is not None:
            try: self.lock.seek(0); msvcrt.locking(self.lock.fileno(),msvcrt.LK_UNLCK,1)
            finally: self.lock.close(); self.lock = None

    def identity(self, pid):
        handle = self.open_process(0x1000|0x100000,False,pid); self.api.check(handle)
        try: return {'pid':pid,**self.api.identity(handle)}
        finally: self.api.close(handle)

    def _ledger(self):
        value = load(self.directory/'ledger.json')
        need(value['capability_sha256'] == record(self.directory/'capability.json')['sha256'] and
             type(value['allocations']) is list, 'group_registry_capability_changed')
        need(len({a['group_id'] for a in value['allocations']}) == len(value['allocations']) and
             all(a['state'] in ('held','closed') for a in value['allocations']), 'group_registry_ledger_corrupt')
        return value

    def quantities(self):
        ledger = self._ledger()
        held = sum(a['reserved_output_bytes'] for a in ledger['allocations'] if a['state'] == 'held')
        committed = sum(a['actual_output_bytes'] for a in ledger['allocations'] if a['state'] == 'closed')
        return {'reserved_output_bytes':held,'committed_output_bytes':committed,
                'available_output_bytes':self.capability['disk_capacity_bytes']-held-committed}

    def begin(self, workers, reserved_output_bytes):
        need(self.lock is not None, 'group_registry_lock_required')
        require_no_group_reservation(self.lock_file)
        ledger = self._ledger()
        need(not any(a['state'] == 'held' for a in ledger['allocations']), 'group_registry_unresolved_allocation')
        need(type(workers) is list and 1 <= len(workers) <= self.maximum_workers and
             len({w['case_id'] for w in workers}) == len(workers), 'group_registry_worker_inventory')
        for w in workers:
            need(set(w) == {'case_id','python','entry','arguments','memory_bytes','maximum_processes','maximum_wall_seconds'} and
                 type(w['case_id']) is str and re.fullmatch('[a-z][a-z0-9_]{1,159}',w['case_id']) and
                 type(w['memory_bytes']) is int and 64*1024**2 <= w['memory_bytes'] <= 64*1024**3,
                 'group_registry_worker_request')
        amount = self.capability['coordinator_memory_bytes']+sum(w['memory_bytes'] for w in workers)
        need(amount <= self.capability['memory_capacity_bytes'], 'group_registry_memory_capacity')
        need(type(reserved_output_bytes) is int and 0 < reserved_output_bytes <= self.quantities()['available_output_bytes'],
             'group_registry_output_capacity')
        status = self.api.Memory(); status.length = C.sizeof(status); self.api.check(self.api.memory_status(C.byref(status)))
        need(status.available_physical >= amount+self.capability['minimum_free_memory_bytes'], 'group_registry_available_memory')
        need(shutil.disk_usage(self.directory).free >= reserved_output_bytes+self.capability['minimum_free_disk_bytes'],
             'group_registry_available_disk')
        group_id = str(uuid.uuid4()); directory = self.directory/'groups'/group_id; directory.mkdir()
        declared = []
        for ordinal, worker in enumerate(workers):
            declared.append({**worker,'python':record(private(worker['python']).resolve(strict=True)),
                'entry':record(private(worker['entry']).resolve(strict=True)),
                'job_name':'Local\\AxoneWorker-'+str(uuid.uuid4()),'output':str(directory/('w'+str(ordinal)))})
        manifest = {'kind':'axone_windows_group_manifest','schema_version':1,'group_id':group_id,
            'pool_id':self.capability['pool_id'],'owner':self.owner,'workers':declared,
            'reserved_output_bytes':reserved_output_bytes,'reserved_memory_bytes':amount,
            'available_memory_bytes_before':int(status.available_physical),
            'created_utc':datetime.now(timezone.utc).isoformat(),'scientific_execution_authorized':False}
        write(directory/'manifest.json',manifest)
        write(directory/'state.json',{'state':'held','bindings':{},'attachments':{},'closure':None})
        allocation = {'group_id':group_id,'state':'held','reserved_output_bytes':reserved_output_bytes,
                      'actual_output_bytes':None,'manifest':record(directory/'manifest.json')}
        ledger['allocations'].append(allocation); write(self.directory/'ledger.json',ledger,replace=True)
        write(self.guard,{'kind':'axone_windows_group_active_guard','schema_version':1,'pool_id':self.capability['pool_id'],
                         'registry':str(self.directory),'group_id':group_id,'manifest':allocation['manifest']})
        return manifest

    def _manifest(self, group_id):
        ledger = self._ledger(); found = [a for a in ledger['allocations'] if a['group_id'] == group_id]
        need(len(found) == 1 and found[0]['state'] == 'held', 'group_registry_held_allocation_required')
        path = self.directory/'groups'/group_id/'manifest.json'
        need(record(path) == found[0]['manifest'], 'group_registry_manifest_changed')
        expected = {'kind':'axone_windows_group_active_guard','schema_version':1,'pool_id':self.capability['pool_id'],
                    'registry':str(self.directory),'group_id':group_id,'manifest':found[0]['manifest']}
        need((self.guard.exists() and load(self.guard) == expected) or
             (not self.guard.exists() and self.allow_recovery), 'group_registry_active_guard_changed')
        return load(path),found[0]

    def register_before_resume(self, group_id, case_id, binding):
        need(self.lock is not None, 'group_registry_lock_required')
        manifest,_ = self._manifest(group_id); need(manifest['owner'] == self.owner, 'group_registry_wrong_owner')
        worker = [w for w in manifest['workers'] if w['case_id'] == case_id]
        need(len(worker) == 1 and binding['job_name'] == worker[0]['job_name'] and
             binding == {'job_name':binding['job_name'],**self.identity(binding['pid'])}, 'group_registry_worker_binding')
        state_path = self.directory/'groups'/group_id/'state.json'; state = load(state_path)
        need(state['state'] == 'held' and case_id not in state['bindings'], 'group_registry_binding_already_registered')
        ordinal = [w['case_id'] for w in manifest['workers']].index(case_id)
        write(state_path.parent/('registration-'+str(ordinal)+'.json'),{
            'kind':'axone_windows_group_slot_registration','schema_version':1,'group_id':group_id,
            'case_id':case_id,'manifest':record(state_path.parent/'manifest.json'),
            'binding':binding,'attachment':state['attachments'].get(case_id)})
        state['bindings'][case_id] = binding; write(state_path,state,replace=True)

    def attach_before_start(self, group_id, case_id, path):
        need(self.lock is not None, 'group_registry_lock_required')
        manifest,_ = self._manifest(group_id); need(manifest['owner'] == self.owner, 'group_registry_wrong_owner')
        directory = self.directory/'groups'/group_id; path = private(path).resolve(strict=True)
        need(path.parent == directory and case_id in {w['case_id'] for w in manifest['workers']},
             'group_registry_attachment_scope')
        state = load(directory/'state.json')
        need(not state['bindings'] and case_id not in state['attachments'], 'group_registry_attachment_after_start_or_duplicate')
        state['attachments'][case_id] = record(path); write(directory/'state.json',state,replace=True)

    def kernel_jobs(self, manifest):
        values = []
        for worker in manifest['workers']:
            C.set_last_error(0); handle = self.open_job(0x4,False,worker['job_name'])
            if handle:
                try:
                    pids = self.api.pids(handle); need(not pids, 'group_registry_job_still_has_processes')
                    values.append({'job_name':worker['job_name'],'kernel_state':'opened_empty','pids':pids})
                finally: self.api.close(handle)
            else:
                need(C.get_last_error() == 2, 'group_registry_job_closure_unknown')
                values.append({'job_name':worker['job_name'],'kernel_state':'object_absent','pids':[]})
        return values

    def close(self, group_id, results):
        need(self.lock is not None, 'group_registry_lock_required')
        manifest,_ = self._manifest(group_id); need(manifest['owner'] == self.owner, 'group_registry_wrong_owner')
        need(type(results) is dict and set(results) == {w['case_id'] for w in manifest['workers']},
             'group_registry_result_inventory')
        for worker in manifest['workers']:
            result = results[worker['case_id']]
            need(result['all_processes_closed'] is True and result['job_name'] == worker['job_name'] and
                 result == load(Path(worker['output'])/'result.json'), 'group_registry_worker_not_closed')
        return self._finalize(manifest,{'mode':'owned_jobs_closed','jobs':self.kernel_jobs(manifest)})

    def recover(self, group_id):
        need(self.lock is not None and self.allow_recovery, 'group_registry_explicit_recovery_required')
        manifest,_ = self._manifest(group_id); owner = manifest['owner']
        C.set_last_error(0); handle = self.open_process(0x1000|0x100000,False,owner['pid'])
        if handle:
            try:
                if self.api.running(handle):
                    identity = self.api.identity(handle)
                    need(identity['creation_filetime'] != owner['creation_filetime'], 'group_registry_original_owner_alive')
                    owner_state = 'pid_reused_original_creation_absent'
                else: owner_state = 'original_process_handle_signalled'
            finally: self.api.close(handle)
        else:
            need(C.get_last_error() == 87, 'group_registry_owner_state_unknown')
            owner_state = 'original_pid_absent'
        return self._finalize(manifest,{'mode':'explicit_kernel_recovery','owner_state':owner_state,
                                      'jobs':self.kernel_jobs(manifest)})

    def _finalize(self, manifest, closure):
        directory = self.directory/'groups'/manifest['group_id']; state = load(directory/'state.json')
        need(not self.guard.exists() or load(self.guard)['manifest'] == record(directory/'manifest.json'),
             'group_registry_active_guard_changed')
        state.update(state='closed',closure=closure); write(directory/'state.json',state,replace=True)
        # A guard copy belongs to the closed group, so its bytes enter the debit.
        if self.guard.exists(): self.guard.rename(directory/'guard.released.json')
        actual = sum(p.stat().st_size for p in directory.rglob('*') if p.is_file())
        ledger = self._ledger(); item = next(a for a in ledger['allocations'] if a['group_id'] == manifest['group_id'])
        item.update(state='closed',actual_output_bytes=actual); write(self.directory/'ledger.json',ledger,replace=True)
        return {'group_id':manifest['group_id'],'all_owned_worker_jobs_closed':True,'closure':closure,
                'actual_output_bytes':actual,'exceeded_reservation':actual > manifest['reserved_output_bytes'],
                'quantities':self.quantities(),'scientific_verdict':None}
