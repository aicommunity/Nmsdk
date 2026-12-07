"""Exercise the production cgroup observer under concurrent retirement/errors."""
import errno
import unittest
from unittest.mock import Mock, patch

from ..contained_process import _populated
from ..native_evidence import EvidenceError


class CgroupEventsRetirement(unittest.TestCase):
    def observe(self, results):
        group = Mock()
        events = group.__truediv__ = Mock()
        events.return_value.read_text.side_effect = results
        return group, events.return_value.read_text

    def test_retirement_retry_must_observe_membership_not_assume_empty(self):
        for populated in (False, True):
            with self.subTest(populated=populated):
                group, read = self.observe([
                    OSError(errno.ENODEV, 'No such device'),
                    'populated '+str(int(populated))+'\nfrozen 0\n'])
                with patch('Scripts.StructTrain.TimeLearner.contained_process.time.sleep') as sleep:
                    self.assertIs(_populated(group), populated)
                self.assertEqual(read.call_count, 2)
                sleep.assert_called_once_with(.01)

    def test_persistent_device_error_remains_an_error_with_bounded_retries(self):
        group, read = self.observe([OSError(errno.ENODEV, 'No such device')]*3)
        with patch('Scripts.StructTrain.TimeLearner.contained_process.time.sleep') as sleep:
            with self.assertRaises(OSError) as caught:
                _populated(group)
        self.assertEqual(caught.exception.errno, errno.ENODEV)
        self.assertEqual(read.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_permission_error_is_not_treated_as_retirement(self):
        group, read = self.observe([PermissionError(errno.EACCES, 'Permission denied')])
        with patch('Scripts.StructTrain.TimeLearner.contained_process.time.sleep') as sleep:
            with self.assertRaises(PermissionError):
                _populated(group)
        self.assertEqual(read.call_count, 1)
        sleep.assert_not_called()

    def test_subsequently_absent_group_uses_existing_absence_contract(self):
        group, read = self.observe([OSError(errno.ENODEV, 'No such device'), FileNotFoundError()])
        with patch('Scripts.StructTrain.TimeLearner.contained_process.time.sleep'):
            self.assertFalse(_populated(group))
        self.assertEqual(read.call_count, 2)

    def test_malformed_membership_is_not_retried_or_accepted(self):
        group, read = self.observe(['populated unknown\n'])
        with patch('Scripts.StructTrain.TimeLearner.contained_process.time.sleep') as sleep:
            with self.assertRaisesRegex(EvidenceError, 'contained_cgroup_events_invalid'):
                _populated(group)
        self.assertEqual(read.call_count, 1)
        sleep.assert_not_called()


if __name__ == '__main__':
    unittest.main()
