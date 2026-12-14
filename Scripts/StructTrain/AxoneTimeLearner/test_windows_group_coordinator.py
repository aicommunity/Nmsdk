"""Actual Windows host lock, durable quantities, crashes and kernel recovery."""
from copy import deepcopy
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_group_reservation import GroupReservation, load, write
from windows_group_coordinator import GroupRun
from Scripts.StructTrain.TimeLearner.windows_process import require_no_group_reservation

MIB = 1024**2
GIB = 1024**3


class WindowsGroupCoordinator(unittest.TestCase):
    def setUp(self):
        name = 'case-'+hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12]
        self.root = Path(os.environ['AXONE_GROUP_COORDINATOR_TEST_ROOT']).resolve(strict=True)/name
        self.root.mkdir(exist_ok=False)
        write(self.root/'case-name.json',{'test_method':self._testMethodName})
        self.entry = Path(__file__).with_name('windows_worker_probe.py')

    def registry(self, **overrides):
        values = dict(disk_capacity_bytes=16*MIB,memory_capacity_bytes=2*GIB,coordinator_memory_bytes=512*MIB,
                      minimum_free_memory_bytes=GIB,minimum_free_disk_bytes=GIB)
        values.update(overrides)
        return GroupReservation.create(self.root/'registry',self.root/'host.lock',**values)

    def workers(self, count=1, mode='positive', release=None):
        return [dict(case_id='case_'+str(i),python=str(Path(sys.executable).resolve()),entry=str(self.entry),
            arguments=[mode,*(['--release',str(release)] if release else [])],memory_bytes=256*MIB,
            maximum_processes=8,maximum_wall_seconds=15) for i in range(count)]

    def ready(self, run):
        deadline = time.monotonic()+5
        while not all((w.output/'ready.json').exists() for w in run.workers.values()):
            if any(w.poll() is not None for w in run.workers.values()) or time.monotonic() > deadline:
                self.fail('service workers did not become ready')
            time.sleep(.025)

    def test_three_workers_hold_one_host_lock_until_kernel_closure(self):
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            with GroupRun(registry,self.workers(3,'wait-file',release),2*MIB) as run:
                self.ready(run)
                state = load(run.directory/'state.json')
                self.assertEqual(len(state['bindings']),3)
                self.assertEqual(len({b['job_name'] for b in state['bindings'].values()}),3)
                with self.assertRaises(OSError):
                    with GroupReservation(registry.directory): pass
                self.assertEqual(registry.quantities()['reserved_output_bytes'],2*MIB)
                release.write_text('{}'); result = run.wait()
            self.assertTrue(result['all_workers_completed'])
            self.assertTrue(result['reservation_closure']['all_owned_worker_jobs_closed'])
            self.assertEqual(registry.quantities()['reserved_output_bytes'],0)
            self.assertFalse(registry.guard.exists())
        write(self.root/'observed-closure.json',result)

    def test_memory_sum_is_refused_before_any_group_is_reserved(self):
        registry = self.registry(memory_capacity_bytes=GIB)
        with registry:
            with self.assertRaisesRegex(RuntimeError,'memory_capacity'):
                registry.begin(self.workers(3),MIB)
            self.assertEqual(registry.quantities()['reserved_output_bytes'],0)
            self.assertFalse(registry.guard.exists())
            self.assertFalse(any((registry.directory/'groups').iterdir()))

    def test_committed_output_cannot_be_borrowed_again_as_free_capacity(self):
        registry = self.registry(disk_capacity_bytes=64*1024)
        with registry:
            with GroupRun(registry,self.workers(),64*1024) as run: result = run.wait()
            quantity = registry.quantities()
            self.assertGreater(quantity['committed_output_bytes'],0)
            self.assertEqual(quantity['available_output_bytes'],64*1024-result['reservation_closure']['actual_output_bytes'])
            with self.assertRaisesRegex(RuntimeError,'output_capacity'):
                registry.begin(self.workers(),64*1024)

    def test_original_live_owner_prevents_recovery_even_after_unlock(self):
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            run = GroupRun(registry,self.workers(1,'wait-file',release),MIB); self.ready(run)
        registry.allow_recovery = True
        with registry:
            try:
                with self.assertRaisesRegex(RuntimeError,'original_owner_alive'):
                    registry.recover(run.manifest['group_id'])
                self.assertEqual(registry.quantities()['reserved_output_bytes'],MIB)
            finally: run.cancel()

    def test_owner_crash_keeps_reservation_until_explicit_kernel_recovery(self):
        release = self.root/'crash-now.json'; ready = self.root/'coordinator-ready.json'
        probe = Path(__file__).with_name('windows_group_probe.py')
        with (self.root/'owner.stdout.log').open('xb') as stdout,(self.root/'owner.stderr.log').open('xb') as stderr:
            parent = subprocess.Popen([sys.executable,'-I','-S','-B',str(probe),'--registry',str(self.root/'registry'),
                '--lock',str(self.root/'host.lock'),'--release',str(release),'--ready',str(ready)],
                stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                deadline = time.monotonic()+10
                while not ready.exists():
                    if parent.poll() is not None or time.monotonic() > deadline: self.fail('crash owner did not register group')
                    time.sleep(.025)
                binding = load(ready)
                registry = GroupReservation(self.root/'registry')
                state = load(registry.directory/'groups'/binding['group_id']/'state.json')
                handles = []
                try:
                    for child in state['bindings'].values():
                        handle = registry.open_process(0x1000|0x100000,False,child['pid']); registry.api.check(handle)
                        handles.append(handle)
                        self.assertEqual(registry.api.identity(handle)['creation_filetime'],child['creation_filetime'])
                    release.write_text('{}'); self.assertEqual(parent.wait(timeout=10),79)
                    for handle in handles: self.assertEqual(registry.api.wait(handle,10000),0)
                finally:
                    for handle in handles: registry.api.close(handle)
                with self.assertRaisesRegex(Exception,'unresolved_group_reservation'):
                    with registry: pass
                with self.assertRaisesRegex(Exception,'unresolved_group_reservation'):
                    require_no_group_reservation(registry.lock_file)
                self.assertEqual(registry.quantities()['reserved_output_bytes'],2*MIB)
                recovered = GroupReservation(self.root/'registry',allow_recovery=True)
                with recovered:
                    closure = recovered.recover(binding['group_id'])
                    self.assertTrue(closure['all_owned_worker_jobs_closed'])
                    self.assertEqual(closure['closure']['mode'],'explicit_kernel_recovery')
                    self.assertEqual(len(closure['closure']['jobs']),2)
                    self.assertEqual(recovered.quantities()['reserved_output_bytes'],0)
                    with GroupRun(recovered,self.workers(),MIB) as run: self.assertTrue(run.wait()['all_workers_completed'])
                write(self.root/'crash-recovery-readback.json',closure)
            finally:
                if parent.poll() is None: parent.terminate(); parent.wait(timeout=10)

    def test_pid_reuse_readback_cannot_release_a_live_kernel_job(self):
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            run = GroupRun(registry,self.workers(1,'wait-file',release),MIB); self.ready(run)
        registry.allow_recovery = True
        with registry:
            original = registry.api.identity
            registry.api.identity = lambda handle: {**original(handle),'creation_filetime':'0'}
            try:
                with self.assertRaisesRegex(RuntimeError,'job_still_has_processes'):
                    registry.recover(run.manifest['group_id'])
                self.assertEqual(registry.quantities()['reserved_output_bytes'],MIB)
            finally: registry.api.identity = original; run.cancel()

    def test_unknown_kernel_readback_keeps_whole_reservation(self):
        registry = self.registry()
        with registry:
            run = GroupRun(registry,self.workers(),MIB); original = registry.open_job
            def unavailable(*_): C.set_last_error(5); return None
            registry.open_job = unavailable
            try:
                with self.assertRaisesRegex(RuntimeError,'job_closure_unknown'): run.wait()
                self.assertEqual(registry.quantities()['reserved_output_bytes'],MIB)
                self.assertTrue(registry.guard.exists())
            finally: registry.open_job = original
            closure = registry.close(run.manifest['group_id'],run.results)
            self.assertTrue(closure['all_owned_worker_jobs_closed'])
            write(self.root/'explicit-finish-after-readback-fault.json',closure)

    def test_registration_failure_closes_started_and_unstarted_slots(self):
        registry = self.registry()
        with registry:
            def unavailable(*_): raise RuntimeError('fixture_registration_failed')
            registry.register_before_resume = unavailable
            with self.assertRaisesRegex(RuntimeError,'fixture_registration_failed'):
                GroupRun(registry,self.workers(2),MIB)
            self.assertEqual(registry.quantities()['reserved_output_bytes'],0)
            self.assertFalse(registry.guard.exists())
            group = next((registry.directory/'groups').iterdir())
            result = load(group/'run-result.json')
            self.assertFalse(result['all_workers_completed'])
            self.assertEqual(result['workers']['case_1']['execution'],'not_started')

    def test_failed_worker_does_not_replace_or_cancel_another_result(self):
        registry = self.registry(); workers = self.workers(2); workers[0]['arguments'] = ['memory-excess']
        with registry:
            with GroupRun(registry,workers,MIB) as run: result = run.wait()
            self.assertFalse(result['all_workers_completed'])
            self.assertEqual(result['workers']['case_0']['execution'],'process_error')
            self.assertEqual(result['workers']['case_1']['execution'],'completed')
            self.assertEqual(registry.quantities()['reserved_output_bytes'],0)

    def test_changed_guard_refuses_close_without_refunding_resources(self):
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            run = GroupRun(registry,self.workers(1,'wait-file',release),MIB); self.ready(run)
            original = registry.guard.read_bytes(); modified = load(registry.guard); modified['group_id'] = 'wrong'
            write(registry.guard,modified,replace=True); release.write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'active_guard_changed'): run.wait()
            self.assertEqual(registry.quantities()['reserved_output_bytes'],MIB)
            registry.guard.write_bytes(original)
            closure = registry.close(run.manifest['group_id'],run.results)
            write(self.root/'explicit-finish-after-guard-fixture.json',closure)

    def test_one_cancelled_slot_does_not_refund_the_active_group(self):
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            with GroupRun(registry,self.workers(2,'wait-file',release),MIB) as run:
                self.ready(run); run.cancel('case_0')
                self.assertEqual(registry.quantities()['reserved_output_bytes'],MIB)
                self.assertIsNone(run.workers['case_1'].poll())
                release.write_text('{}'); result = run.wait()
            self.assertFalse(result['all_workers_completed'])
            self.assertEqual(registry.quantities()['reserved_output_bytes'],0)

    def test_native_backend_guard_refuses_before_creating_a_process(self):
        from Scripts.StructTrain.TimeLearner import windows_process as backend
        from Scripts.StructTrain.TimeLearner.runtime import file_record
        registry = self.registry(); release = self.root/'release.json'
        with registry:
            run = GroupRun(registry,self.workers(1,'wait-file',release),MIB); self.ready(run)
        metadata = file_record(Path(backend.__file__))
        manifest = {'windows_backend':metadata,'build_flags':{'windows_backend_sha256':metadata['sha256']},
            'loader_environment':{k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')},
            'windows_source_root':str(Path(__file__).resolve().parents[3])}
        try:
            # Deliberately fake only runtime admission. The guard must fail
            # before source_closure, CreateJob or CreateProcess are reached.
            with patch.object(backend,'verify_runtime',return_value=Path(sys.executable).resolve()):
                result = backend.execute(manifest,[],self.root,self.root/'refused-native',
                    maximum_wall_seconds=1,memory_bytes=64*MIB,maximum_processes=1,lock_file=registry.lock_file)
            self.assertEqual(result['reason'],'windows_unresolved_group_reservation')
            self.assertIs(result['child_resumed'],False)
            self.assertIs(result['all_processes_closed'],True)
            self.assertFalse((self.root/'refused-native/owned-process.json').exists())
        finally:
            registry.allow_recovery = True
            with registry: run.cancel()


if __name__ == '__main__':
    unittest.main()
