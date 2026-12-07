import errno
import json
from pathlib import Path
import tempfile
import unittest
import sys
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.TimeLearner.workflow_guard import (
    LiveOutputBudget, check_workflow_state, monitor_failure, persist_monitor_failure)
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.native_process_policy import execute_native

POLICY = dict(kind='timelearner_native_process_policy', schema_version=1,
              backend='bound_cgroup', memory_bytes=1024**3, tasks=64, cooperative_capture=True)


@unittest.skipUnless(sys.platform == 'linux', 'Linux allocated-byte accounting')
class LiveOutputBudgetTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.parent = Path(self.directory.name)
        self.output = self.parent / 'native-not-created-yet'

    def test_preflight_may_measure_the_declared_missing_output(self):
        guard = LiveOutputBudget(self.output, 1024**2)
        self.assertEqual(guard.measure(), 0)
        self.assertEqual(guard.measure(), 0)
        self.assertFalse(guard.created)
        self.assertFalse(self.output.exists())

    def test_creation_after_preflight_is_measured_and_charged(self):
        guard = LiveOutputBudget(self.output, 1024**2)
        self.assertEqual(guard.measure(), 0)
        self.output.mkdir()
        (self.output / 'actual-output').write_bytes(b'primary' * 1024)
        used = guard.measure()
        self.assertGreaterEqual(used, 7 * 1024)
        self.assertTrue(guard.created)
        self.assertEqual(guard.snapshot()['last_allocated_bytes'], used)

    def test_missing_root_after_observed_creation_is_fatal(self):
        guard = LiveOutputBudget(self.output, 1024**2)
        self.output.mkdir()
        guard.measure()
        self.output.rmdir()
        with self.assertRaises(FileNotFoundError):
            guard.measure()

    def test_real_allocated_output_over_budget_is_rejected(self):
        guard = LiveOutputBudget(self.output, 1)
        self.output.mkdir()
        (self.output / 'actual-output').write_bytes(b'x' * 65536)
        with self.assertRaisesRegex(EvidenceError, 'workflow_output_budget_exhausted'):
            guard.measure()
        self.assertGreater(guard.last_allocated_bytes, 1)

    def test_file_cannot_substitute_for_output_directory(self):
        self.output.write_bytes(b'not-a-directory')
        with self.assertRaisesRegex(EvidenceError, 'plain_directory_required'):
            LiveOutputBudget(self.output, 1024).measure()

    def test_symlink_cannot_substitute_for_output_directory(self):
        actual = self.parent / 'actual-directory'
        actual.mkdir()
        self.output.symlink_to(actual, target_is_directory=True)
        with self.assertRaisesRegex(EvidenceError, 'plain_directory_required'):
            LiveOutputBudget(self.output, 1024).measure()

    def test_relative_output_is_rejected(self):
        with self.assertRaises(EvidenceError):
            LiveOutputBudget('relative-output', 1024)

    def test_zero_budget_is_rejected(self):
        with self.assertRaises(EvidenceError):
            LiveOutputBudget(self.output, 0)

    def test_boolean_budget_is_rejected(self):
        with self.assertRaises(EvidenceError):
            LiveOutputBudget(self.output, True)


class WorkflowFailureTest(unittest.TestCase):
    def first_failure(self):
        try:
            raise FileNotFoundError(errno.ENOENT, 'output not created', '/declared/native/output')
        except FileNotFoundError as error:
            return monitor_failure(error, phase='baseline/preflight', elapsed_seconds=2.5)

    def test_monitor_reason_does_not_become_elapsed_budget(self):
        with self.assertRaisesRegex(EvidenceError, 'workflow_monitor_failed:FileNotFoundError:'):
            check_workflow_state([self.first_failure()], 35 * 60, 6 * 3600)

    def test_first_monitor_failure_survives_a_later_timeout(self):
        with self.assertRaisesRegex(EvidenceError, 'workflow_monitor_failed:FileNotFoundError:'):
            check_workflow_state([self.first_failure()], 10 * 3600, 6 * 3600)

    def test_elapsed_budget_has_its_own_reason(self):
        with self.assertRaisesRegex(EvidenceError, '^workflow_whole_wall_budget_exhausted$'):
            check_workflow_state([], 3600, 3600)

    def test_valid_live_budget_does_not_fail(self):
        check_workflow_state([], 35 * 60, 6 * 3600)

    def test_nonfinite_elapsed_is_not_accepted(self):
        with self.assertRaisesRegex(EvidenceError, 'invalid_wall_budget'):
            check_workflow_state([], float('nan'), 3600)

    def test_malformed_failure_cannot_mask_the_original_stop_axis(self):
        with self.assertRaisesRegex(EvidenceError, 'failure_record_required'):
            check_workflow_state([dict(error=None, reason=12)], 2.5, 3600)

    def test_durable_diagnostic_keeps_phase_type_reason_and_traceback(self):
        failure = self.first_failure()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'monitor-failure.json'
            persist_monitor_failure(path, failure)
            actual = json.loads(path.read_bytes())
            self.assertEqual(actual, failure)
            self.assertEqual(actual['error'], 'FileNotFoundError')
            self.assertEqual(actual['phase'], 'baseline/preflight')
            self.assertIn('/declared/native/output', actual['reason'])
            self.assertIn('raise FileNotFoundError', actual['traceback'])

    def test_diagnostic_does_not_overwrite_the_first_failure(self):
        failure = self.first_failure()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'monitor-failure.json'
            persist_monitor_failure(path, failure)
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                persist_monitor_failure(path, dict(reason='later failure'))
            self.assertEqual(path.read_bytes(), before)


class OperationalMonitorRoutingTest(unittest.TestCase):
    def test_pipeline_rejects_noncallable_before_reading_job_or_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'not-created'
            with self.assertRaisesRegex(EvidenceError, 'pipeline_monitor_not_callable'):
                run_job('physical-model-evaluate', 'missing-job', None, 'missing-runtime',
                        output, 60, process_policy=POLICY, monitor=object())
            self.assertFalse(output.exists())

    def test_pipeline_rejects_legacy_monitor_before_reading_job(self):
        with self.assertRaisesRegex(EvidenceError, 'pipeline_monitor_requires_containment'):
            run_job('evaluate', 'missing-job', None, 'missing-runtime',
                    'not-created', 60, monitor=lambda state: None)

    def test_latched_monitor_failure_prevents_a_new_pipeline_launch(self):
        calls = []
        def monitor(state):
            calls.append(state)
            raise EvidenceError('retained_monitor_failure')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'not-created'
            with self.assertRaisesRegex(EvidenceError, 'retained_monitor_failure'):
                run_job('physical-model-evaluate', 'missing-job', None, 'missing-runtime',
                        output, 60, process_policy=POLICY, monitor=monitor)
            self.assertEqual(calls, [None])
            self.assertFalse(output.exists())

    def test_adapter_forwards_actual_supervisor_state_callback(self):
        states = []
        def monitor(state):
            states.append(state)
            raise EvidenceError('operational_stop')
        def supervisor(*args, **options):
            options['monitor'](dict(all_processes_closed=False))
        with patch('Scripts.StructTrain.TimeLearner.contained_runner.execute', side_effect=supervisor):
            with self.assertRaisesRegex(EvidenceError, 'operational_stop'):
                execute_native({}, [], '.', '.', 60, POLICY, monitor=monitor)
        self.assertEqual(states, [dict(all_processes_closed=False)])

    def test_adapter_rejects_noncallable_monitor_before_launch(self):
        with self.assertRaisesRegex(EvidenceError, 'native_process_monitor_not_callable'):
            execute_native({}, [], '.', '.', 60, POLICY, monitor=object())


if __name__ == '__main__':
    unittest.main()
