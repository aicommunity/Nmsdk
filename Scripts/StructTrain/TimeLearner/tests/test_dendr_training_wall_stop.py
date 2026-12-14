"""Boundary admission only: no Native, DATA decoding or scientific retries."""
import unittest
from unittest.mock import Mock, patch

from Scripts.StructTrain.TimeLearner.dendr_training_condition import postrestore_before_deadline


class TrainingWallStop(unittest.TestCase):
    def test_expired_or_subsecond_budget_never_launches_final_measurements(self):
        for now in (101., 100., 99.001):
            with self.subTest(now=now):
                invoke = Mock()
                self.assertEqual(postrestore_before_deadline(100., invoke, clock=lambda: now),
                    ('not_run_training_wall_budget_exhausted', None))
                invoke.assert_not_called()

    def test_exact_one_second_and_remaining_time_are_preserved(self):
        for remaining in (1., 1.5, 21600., 86400.):
            with self.subTest(remaining=remaining):
                result = object()
                invoke = Mock(return_value=result)
                self.assertEqual(postrestore_before_deadline(100000., invoke,
                    clock=lambda: 100000.-remaining), ('completed', result))
                invoke.assert_called_once_with(min(21600, remaining))

    def test_clock_is_sampled_at_admission_after_job_preparation(self):
        with patch('Scripts.StructTrain.TimeLearner.dendr_training_condition.time.monotonic') as clock:
            clock.return_value = 10.
            # Preparing a job may consume the entire remaining wall budget.
            clock.return_value = 101.
            invoke = Mock()
            self.assertEqual(postrestore_before_deadline(100., invoke),
                ('not_run_training_wall_budget_exhausted', None))
            clock.assert_called_once_with()
            invoke.assert_not_called()

    def test_admitted_phase_failure_remains_a_technical_failure(self):
        failure = RuntimeError('contained_native_timeout')
        invoke = Mock(side_effect=failure)
        with self.assertRaises(RuntimeError) as caught:
            postrestore_before_deadline(100., invoke, clock=lambda: 90.)
        self.assertIs(caught.exception, failure)

    def test_nonfinite_clocks_fail_closed_without_launch(self):
        for deadline, now in ((float('nan'), 0.), (float('inf'), 0.),
                              (100., float('nan')), (100., float('-inf'))):
            with self.subTest(deadline=deadline, now=now):
                invoke = Mock()
                with self.assertRaisesRegex(ValueError, 'nonfinite_training_wall_clock'):
                    postrestore_before_deadline(deadline, invoke, clock=lambda: now)
                invoke.assert_not_called()


if __name__ == '__main__':
    unittest.main()
