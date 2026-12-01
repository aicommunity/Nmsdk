"""Actual .15 Windows jobs, identities, overlap, cancellation and descendants."""
from contextlib import ExitStack
import ctypes as C
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_owned_worker import OwnedWorker


class WindowsOwnedWorker(unittest.TestCase):
    def setUp(self):
        self.root = Path(os.environ['AXONE_OWNED_WORKER_TEST_ROOT']).resolve(strict=True)/self._testMethodName
        self.root.mkdir(exist_ok=False)
        self.entry = Path(__file__).with_name('windows_worker_probe.py')

    def start(self, name, mode='positive', *, entry=None, wall=10, arguments=None, processes=8):
        return OwnedWorker(python=sys.executable, entry=entry or self.entry,
            arguments=[mode,*(arguments or [])], output=self.root/name,
            memory_bytes=256*1024**2, maximum_processes=processes, maximum_wall_seconds=wall)

    def ready(self, worker):
        deadline = time.monotonic()+5
        while not (worker.output/'ready.json').exists():
            if worker.poll() is not None or time.monotonic() > deadline:
                self.fail('owned worker did not become ready: '+str(worker.result))
            time.sleep(.025)
        value = json.loads((worker.output/'ready.json').read_bytes())
        self.assertEqual(value['pid'], int(worker.process.pid))

    def assert_closed(self, result, execution):
        self.assertEqual(result['ownership_scope'], 'bound_windows_worker_job')
        self.assertIs(result['all_processes_closed'], True)
        self.assertEqual(result['validity'],'valid')
        self.assertEqual(result['execution'],execution)

    def test_positive_start_is_suspended_until_limits_and_identity_are_recorded(self):
        with self.start('positive') as worker:
            result = worker.wait(); self.assert_closed(result,'completed')
        identity = json.loads((worker.output/'owned-process.json').read_bytes())
        limits = json.loads((worker.output/'limits-before-exec.json').read_bytes())
        self.assertIs(identity['suspended_until_limits_applied'], True)
        self.assertTrue(identity['creation_filetime'].isdigit())
        self.assertEqual(identity['job_name'], result['job_name'])
        self.assertEqual(result['process_times']['creation_filetime'],identity['creation_filetime'])
        self.assertGreaterEqual(int(result['process_times']['exit_filetime']),int(identity['creation_filetime']))
        self.assertEqual(limits['memory_bytes'],256*1024**2)
        self.assertEqual(limits['maximum_processes'],8)
        self.assertEqual((worker.output/'stdout.log').read_text().strip(),'owned-worker-positive')

    def test_three_workers_overlap_with_distinct_jobs_processes_and_outputs(self):
        release = self.root/'release.json'
        with ExitStack() as stack:
            workers = [stack.enter_context(self.start(str(i),'wait-file',arguments=['--release',str(release)]))
                       for i in range(3)]
            for worker in workers: self.ready(worker)
            self.assertEqual(len({w.name for w in workers}),3)
            self.assertEqual(len({int(w.process.pid) for w in workers}),3)
            self.assertTrue(all(w.poll() is None for w in workers))
            release.write_text('{}')
            for worker in workers: self.assert_closed(worker.wait(),'completed')

    def test_late_descendant_is_closed_after_main_process_exit(self):
        with self.start('late','late-child') as worker:
            result = worker.wait(); self.assert_closed(result,'descendants_remaining')
        child = json.loads((worker.output/'child-pid.json').read_bytes())
        self.assertIn(child['pid'], result['descendants_at_main_exit'])

    def test_short_lived_descendant_can_close_naturally_within_grace(self):
        with self.start('short','short-child') as worker:
            result = worker.wait(); self.assert_closed(result,'completed')
        self.assertIs(result['descendants_terminated'],False)
        self.assertEqual(result['natural_job_closure_grace_seconds'],.25)

    def test_timeout_closes_owned_job(self):
        with self.start('timeout','sleep',wall=.5) as worker:
            self.assert_closed(worker.wait(),'timeout')

    def test_cancellation_of_one_job_does_not_close_another(self):
        release = self.root/'release.json'
        with ExitStack() as stack:
            first = stack.enter_context(self.start('first','wait-file',arguments=['--release',str(release)]))
            second = stack.enter_context(self.start('second','wait-file',arguments=['--release',str(release)]))
            self.ready(first); self.ready(second)
            self.assert_closed(first.cancel(),'cancelled')
            self.assertIsNone(second.poll())
            release.write_text('{}'); self.assert_closed(second.wait(),'completed')

    def test_changed_entry_file_invalidates_result_after_actual_closure(self):
        entry = self.root/'private-probe.py'; shutil.copyfile(self.entry, entry)
        with self.start('changed','sleep',entry=entry) as worker:
            self.ready(worker); entry.write_bytes(entry.read_bytes()+b'\n# changed fixture\n')
            result = worker.cancel()
        self.assertIs(result['all_processes_closed'], True)
        self.assertEqual(result['validity'],'invalid_or_incomplete')
        self.assertEqual(result['reason'],'owned_worker_input_file_changed')

    def test_identity_readback_mutation_invalidates_and_closes_exact_owned_handle(self):
        with self.start('identity','sleep') as worker:
            self.ready(worker)
            real = worker.api.identity
            worker.api.identity = lambda handle: {**real(handle),'creation_filetime':'0'}
            result = worker.poll()
        self.assertIs(result['all_processes_closed'], True)
        self.assertEqual(result['validity'],'invalid_or_incomplete')
        self.assertEqual(result['reason'],'owned_worker_identity_changed')

    def test_existing_output_cannot_be_overwritten(self):
        output = self.root/'exists'; output.mkdir(); marker = output/'marker'; marker.write_bytes(b'old')
        with self.assertRaisesRegex(RuntimeError,'fresh_output'):
            self.start('exists')
        self.assertEqual(marker.read_bytes(),b'old')

    def test_exit_during_image_query_uses_the_same_signalled_process_handle(self):
        release = self.root/'release.json'
        with self.start('exit-race','wait-file',arguments=['--release',str(release)]) as worker:
            self.ready(worker)
            def exit_during_query(handle):
                release.write_text('{}')
                self.assertEqual(worker.api.wait(handle,5000),0)
                raise PermissionError(5,'fixture_image_query_after_actual_exit')
            worker.api.identity = exit_during_query
            self.assert_closed(worker.poll(),'completed')

    def test_image_query_failure_while_process_stays_live_remains_invalid(self):
        with self.start('live-query-failure','sleep') as worker:
            self.ready(worker)
            def unavailable(_): raise PermissionError(5,'fixture_image_query_while_alive')
            worker.api.identity = unavailable; result = worker.poll()
        self.assertIs(result['all_processes_closed'],True)
        self.assertEqual(result['validity'],'invalid_or_incomplete')
        self.assertIn('fixture_image_query_while_alive',result['reason'])

    def test_exited_main_in_delayed_job_accounting_is_not_a_descendant(self):
        release = self.root/'release.json'
        with self.start('accounting-race','wait-file',arguments=['--release',str(release)]) as worker:
            self.ready(worker); release.write_text('{}')
            self.assertEqual(worker.api.wait(worker.process.process,5000),0)
            original = worker.api.pids; calls = []
            def delayed_main_snapshot(job):
                calls.append(True)
                return [int(worker.process.pid)] if len(calls) == 1 else original(job)
            def unexpected_termination(*_): raise AssertionError('exited main must not trigger termination')
            worker.api.pids = delayed_main_snapshot; worker.api.terminate_job = unexpected_termination
            result = worker.wait(); self.assert_closed(result,'completed')
        self.assertEqual(result['descendants_at_main_exit'],[])
        self.assertEqual(len(result['job_pids_after_main_signal']),1)

    def test_kernel_memory_limit_refuses_excess_allocation(self):
        with self.start('memory','memory-excess') as worker:
            result = worker.wait(); self.assert_closed(result,'process_error')
        self.assertIn('MemoryError',(worker.output/'stderr.log').read_text())
        self.assertNotEqual(result['returncode'],0)

    def test_kernel_process_limit_refuses_an_additional_child(self):
        with self.start('processes','late-child',processes=1) as worker:
            result = worker.wait(); self.assert_closed(result,'process_error')
        self.assertFalse((worker.output/'child-pid.json').exists())
        self.assertEqual(json.loads((worker.output/'limits-before-exec.json').read_bytes())['maximum_processes'],1)

    def test_abrupt_owner_exit_kills_worker_and_kernel_identity_is_observed(self):
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api = _Windows(); kernel = C.WinDLL('kernel32',use_last_error=True)
        open_process = kernel.OpenProcess; open_process.restype = api.W.HANDLE
        open_process.argtypes = [api.W.DWORD,api.W.BOOL,api.W.DWORD]
        open_job = kernel.OpenJobObjectW; open_job.restype = api.W.HANDLE
        open_job.argtypes = [api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
        release = self.root/'crash-now.json'; child_handle = None
        with (self.root/'owner.stdout.log').open('xb') as stdout,(self.root/'owner.stderr.log').open('xb') as stderr:
            parent = subprocess.Popen([sys.executable,'-I','-S','-B',str(self.entry),'owner-crash',
                '--release',str(release)],cwd=self.root,stdout=stdout,stderr=stderr,
                creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                deadline = time.monotonic()+10
                while not (self.root/'owner-ready.json').exists():
                    if parent.poll() is not None or time.monotonic() > deadline:
                        self.fail('owner did not register its actual contained child')
                    time.sleep(.025)
                binding = json.loads((self.root/'owner-ready.json').read_bytes())
                child_handle = open_process(0x1000|0x100000,False,binding['pid']); api.check(child_handle)
                self.assertEqual(api.identity(child_handle),binding['identity'])
                self.assertTrue(api.running(child_handle))
                release.write_text('{}'); self.assertEqual(parent.wait(timeout=10),73)
                self.assertEqual(api.wait(child_handle,10000),0)
                times = [api.W.FILETIME() for _ in range(4)]
                api.check(api.process_times(child_handle,*[C.byref(t) for t in times]))
                creation = str((int(times[0].dwHighDateTime)<<32)|int(times[0].dwLowDateTime))
                self.assertEqual(creation,binding['identity']['creation_filetime'])
                C.set_last_error(0); job = open_job(0x4,False,binding['job_name'])
                if job:
                    try: self.assertEqual(api.pids(job),[])
                    finally: api.close(job)
                    job_state = 'opened_empty'
                else:
                    self.assertEqual(C.get_last_error(),2); job_state = 'object_absent_after_worker_exit'
                (self.root/'crash-readback.json').write_text(json.dumps({'binding':binding,
                    'owner_returncode':73,'owned_process_handle_signalled':True,'job_state':job_state,
                    'creation_filetime_after_exit':creation,
                    'cached_pid_status_used_for_closure':False}),encoding='utf-8')
            finally:
                if parent.poll() is None: parent.terminate(); parent.wait(timeout=10)
                if child_handle: api.close(child_handle)


if __name__ == '__main__':
    unittest.main()
