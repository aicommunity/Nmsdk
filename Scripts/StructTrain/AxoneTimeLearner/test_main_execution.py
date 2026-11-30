"""Data-only resource tests. Native-backend probes raise before any execution."""
from __future__ import annotations
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import main_execution_budget as budget
from main_capacity import DiskCapacity


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        base = Path(os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT']).resolve(strict=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='fixture-', dir=base)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()


class BudgetForecast(unittest.TestCase):
    def test_all_declared_budgets_have_finite_monotone_limits(self):
        basis = dict(complete_windows=331, total_bytes=149751191, whole_process_wall_seconds=6501.389836499991)
        rows = [budget.resource_limits(n, basis) for n in (128, 512, 2048)]
        self.assertEqual([r['maximum_primary_bytes']//budget.GIB for r in rows], [2, 3, 8])
        self.assertLess(rows[0]['maximum_wall_seconds'], rows[1]['maximum_wall_seconds'])
        self.assertEqual(rows[-1]['maximum_wall_seconds'], 86400)
        self.assertTrue(rows[-1]['wall_forecast_capped'])
        for row in rows:
            budget.validate_limits(row)
            self.assertFalse(row['forecast_is_measurement_of_current_condition'])

    def test_nonfinite_basis_does_not_authorize_a_run(self):
        with self.assertRaisesRegex(ValueError, 'basis_wall'):
            budget.resource_limits(128, dict(complete_windows=331, total_bytes=100, whole_process_wall_seconds=float('nan')))


class OutputGuard(DirectoryTest):
    def guard(self, primary=100, logs=50):
        limits = dict(maximum_wall_seconds=60, maximum_memory_bytes=32*1024**2,
            maximum_primary_bytes=primary, maximum_log_bytes=logs, minimum_free_bytes=budget.GIB, guard_poll_seconds=1.)
        return budget.OutputBudgetGuard(self.root, self.root/'cancel.json', limits)

    def test_stop_keeps_the_first_reason_and_does_not_claim_an_atomic_ceiling(self):
        guard = self.guard(); guard.preflight(); (self.root/'payload').write_bytes(b'x'*101)
        guard(dict(pid=123, wall_seconds=1.)); first = (self.root/'cancel.json').read_bytes()
        guard(dict(pid=123, wall_seconds=2.))
        self.assertEqual((self.root/'cancel.json').read_bytes(), first)
        report = guard.report()
        self.assertEqual(report['first_stop']['reason'], 'primary_output_stop_threshold')
        self.assertEqual(report['first_stop']['observed']['total_bytes'], 101)
        self.assertFalse(report['atomic_byte_ceiling_enforced'])
        self.assertFalse(report['process_termination_performed_by_this_guard'])

    def test_log_budget_is_separate_from_primary_bytes(self):
        guard = self.guard(primary=1000); folder = self.root/'native-gate/process'; folder.mkdir(parents=True)
        (folder/'stdout.log').write_bytes(b'x'*51); guard(dict(pid=123, wall_seconds=1.))
        self.assertEqual(guard.report()['first_stop']['reason'], 'log_output_stop_threshold')

    def test_disk_shortage_before_launch_has_no_cancellation_or_process_claim(self):
        guard = self.guard()
        with patch.object(budget.shutil, 'disk_usage', return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(ValueError, 'space_for_case_reservation'):
                guard.preflight()
        self.assertFalse(guard.cancel.exists()); self.assertIsNone(guard.pid)

    def test_running_disk_shortage_requests_the_existing_owner_to_stop(self):
        guard = self.guard()
        with patch.object(budget.shutil, 'disk_usage', return_value=SimpleNamespace(free=0)):
            guard(dict(pid=123, wall_seconds=1.))
        self.assertEqual(json.loads(guard.cancel.read_bytes())['reason'], 'minimum_remaining_disk_space')

    def test_sampling_interval_does_not_create_a_false_continuous_guarantee(self):
        guard = self.guard()
        with patch.object(budget.time, 'monotonic', side_effect=[0., .01, 2.]):
            guard(dict(pid=123, wall_seconds=0.)); (self.root/'payload').write_bytes(b'x'*101)
            guard(dict(pid=123, wall_seconds=.01)); self.assertFalse(guard.cancel.exists())
            guard(dict(pid=123, wall_seconds=2.))
        self.assertTrue(guard.cancel.exists()); self.assertEqual(guard.samples, 2)

    def test_changed_process_identity_is_rejected(self):
        guard = self.guard(); guard(dict(pid=123, wall_seconds=0.))
        with self.assertRaisesRegex(ValueError, 'process_changed'):
            guard(dict(pid=124, wall_seconds=1.))


class CapacityRegistry(DirectoryTest):
    def pool(self):
        disk = self.root/'disk'; disk.mkdir()
        return DiskCapacity.create(self.root/'registry', disk, 'fixture-storage', 'fixture-volume', 1000)

    def reserve(self, pool, attempt='fixture-attempt', amount=600):
        return pool.reserve(attempt, 'axone_fixture_canonical_b128', 'a'*40, amount, 'fixture-owner-nonce')

    def closure(self, attempt, amount):
        # In-memory fixture only. No native pointer file or green process
        # attestation is created by these data tests.
        return dict(kind='axone_server15_archive_pointer', fixture_not_process_attestation=True,
            archive_id='fixture-storage', volume_serial='fixture-volume', attempt_relative='NativeChecks/'+attempt,
            total_bytes=amount, status=dict(role='native', process_closure='bound_windows_job_closed'))

    def test_existing_reservations_reduce_fact_quantity_capacity(self):
        pool = self.pool(); self.reserve(pool)
        with self.assertRaisesRegex(ValueError, 'quantity_exhausted'):
            self.reserve(pool, 'fixture-second', 500)

    def test_duplicate_attempt_cannot_replace_the_immutable_ticket(self):
        pool = self.pool(); path = self.reserve(pool); raw = path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'already_registered'):
            self.reserve(pool)
        self.assertEqual(path.read_bytes(), raw)

    def test_admission_requires_an_unchanged_active_ticket(self):
        pool = self.pool(); path = self.reserve(pool)
        pool.admit(path, case_id='axone_fixture_canonical_b128', root_commit='a'*40, storage_id='fixture-storage', minimum_bytes=600)
        ticket = json.loads(path.read_bytes()); ticket['owner_pid_at_reservation'] += 1
        path.write_text(json.dumps(ticket), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'not_active'):
            pool.admit(path, case_id='axone_fixture_canonical_b128', root_commit='a'*40, storage_id='fixture-storage', minimum_bytes=600)

    def test_age_does_not_release_a_reservation(self):
        pool = self.pool(); path = self.reserve(pool)
        with pool.transaction() as db:
            db.execute('UPDATE allocations SET created_utc=0')
        pool = DiskCapacity(pool.directory)
        admission = pool.admit(path, case_id='axone_fixture_canonical_b128', root_commit='a'*40, storage_id='fixture-storage', minimum_bytes=600)
        self.assertEqual(admission['quantities']['reserved_bytes'], 600)

    def test_wrong_closure_keeps_the_reservation(self):
        pool = self.pool(); path = self.reserve(pool); ticket = json.loads(path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'closure_identity'):
            pool.commit_closed(ticket['token'], 400, self.closure('different-attempt', 400))
        with pool.transaction() as db:
            self.assertEqual(pool.quantities(db)['reserved_bytes'], 600)

    def test_actual_overrun_is_recorded_before_next_admission(self):
        pool = self.pool(); path = self.reserve(pool); ticket = json.loads(path.read_bytes())
        state = pool.commit_closed(ticket['token'], 620, self.closure('fixture-attempt', 620))
        self.assertTrue(state['exceeded_reservation']); self.assertEqual(state['committed_bytes'], 620)
        with self.assertRaisesRegex(ValueError, 'quantity_exhausted'):
            self.reserve(pool, 'fixture-second', 400)


class ProbeReached(RuntimeError):
    pass


class GateHookForwarding(DirectoryTest):
    def probe(self, monitor):
        from Scripts.StructTrain.TimeLearner import native_gate, windows_process
        source = self.root/'source'; source.mkdir()
        runtime = self.root/'runtime'; runtime.mkdir(); exe = runtime/'never-executed.exe'; exe.write_bytes(b'fixture, not an executable')
        manifest = self.root/'runtime.json'
        manifest.write_text(json.dumps(dict(windows_source_root=str(source), source_closure={'fixture': True},
            loader_environment={name: os.environ.get(name) for name in ('PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')})), encoding='utf-8')
        spec = dict(kind='timelearner_native_test_gate', schema_version=7, runtime_manifest=str(manifest), source_root=str(source),
            expected_test_ids=['P4MainPlan.AdmitsCanonicalNs'], maximum_wall_seconds=1., asan_options='',
            cooperative_runtime_capture=True, process_limits=dict(memory_bytes=32*1024**2, maximum_processes=1),
            worker_lock=str(self.root/'never-acquired.lock'), artifact_directories={})
        specification = self.root/'specification.json'; specification.write_text(json.dumps(spec), encoding='utf-8')
        captured = {}
        def stop_before_backend(*args, **kwargs):
            captured.update(kwargs); raise ProbeReached('no process or job is created')
        options = {} if monitor is None else dict(monitor=monitor, cancel_file=self.root/'cancel.json')
        with patch.object(native_gate, 'verify_runtime', return_value=exe), patch.object(native_gate, 'source_closure', return_value={'fixture': True}), \
             patch.object(windows_process, 'execute', side_effect=stop_before_backend):
            with self.assertRaises(ProbeReached):
                native_gate.run_native_gate(specification, self.root/'gate-output', **options)
        self.assertFalse((self.root/'gate-output/native.xml').exists())
        self.assertFalse((self.root/'gate-output/result.json').exists())
        return captured

    def test_monitor_and_cancel_path_reach_the_existing_job_owner(self):
        callback = lambda sample: None; captured = self.probe(callback)
        self.assertIs(captured['monitor'], callback); self.assertEqual(captured['cancel_file'], self.root/'cancel.json')

    def test_legacy_call_does_not_gain_monitor_arguments(self):
        captured = self.probe(None)
        self.assertNotIn('monitor', captured); self.assertNotIn('cancel_file', captured)


if __name__ == '__main__':
    unittest.main(verbosity=2)
