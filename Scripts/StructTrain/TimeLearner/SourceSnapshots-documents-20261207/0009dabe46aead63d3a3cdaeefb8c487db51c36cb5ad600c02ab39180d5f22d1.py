import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import generated_metadata as subject
from ..runtime import file_record


class GeneratedMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve(strict=True)
        self.path = self.root / 'result.json'
        self.value = dict(kind='test_measurement_result', label='цель', counts=dict(TP=1, TN=6, FP=1))

    def write(self, **kw):
        return subject.write_json_record(self.path, self.value, output_root=self.root, **kw)

    def test_exact_record_and_utf8_json(self):
        result = self.write()
        self.assertEqual(result['file'], file_record(self.path))
        self.assertEqual(json.loads(self.path.read_bytes()), self.value)
        self.assertIn('цель'.encode(), self.path.read_bytes())
        self.assertEqual(result['strict_capture_attempts'], 1)
        self.assertFalse(result['immutable_source_capture_changed'])

    def test_existing_source_is_never_overwritten_even_with_identical_bytes(self):
        self.write(); original = self.path.read_bytes()
        with self.assertRaises(FileExistsError): self.write()
        self.assertEqual(self.path.read_bytes(), original)

    def test_new_metadata_settles_without_changing_strict_capture(self):
        calls = []
        def capture(path):
            calls.append(path)
            if len(calls) < 4:
                raise RuntimeError('file changed during provenance capture: ' + str(path))
            return file_record(path)
        with patch.object(subject, 'file_record', side_effect=capture), patch.object(subject.time, 'sleep') as sleep:
            result = self.write()
        self.assertEqual(result['strict_capture_attempts'], 4)
        self.assertEqual(sleep.call_count, 3)
        self.assertEqual(result['file'], file_record(self.path))

    def test_retry_exhaustion_preserves_original_bytes(self):
        message = 'file changed during provenance capture: ' + str(self.path)
        with patch.object(subject, 'file_record', side_effect=RuntimeError(message)) as capture, \
             patch.object(subject.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'file changed during provenance capture'): self.write()
        self.assertEqual(capture.call_count, 6)
        self.assertEqual(sleep.call_count, 5)
        self.assertEqual(json.loads(self.path.read_bytes()), self.value)

    def test_content_change_is_not_treated_as_metadata_settling(self):
        def changed(path):
            path.write_bytes(b'changed actual result')
            raise RuntimeError('file changed during provenance capture: ' + str(path))
        with patch.object(subject, 'file_record', side_effect=changed), patch.object(subject.time, 'sleep') as sleep:
            with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_bytes_changed'): self.write()
        sleep.assert_not_called()

    def test_mutation_after_successful_capture_is_rejected(self):
        def changed(path):
            record = file_record(path); path.write_bytes(b'changed after capture'); return record
        with patch.object(subject, 'file_record', side_effect=changed):
            with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_bytes_changed'): self.write()

    def test_other_file_metadata_error_is_never_retried(self):
        with patch.object(subject, 'file_record', side_effect=RuntimeError('file changed during provenance capture: other.json')), \
             patch.object(subject.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'other.json'): self.write()
        sleep.assert_not_called()

    def test_io_error_is_not_silently_retried(self):
        with patch.object(subject, 'file_record', side_effect=OSError('I/O failed')), \
             patch.object(subject.time, 'sleep') as sleep:
            with self.assertRaises(OSError): self.write()
        sleep.assert_not_called()

    def test_forged_capture_record_is_rejected(self):
        with patch.object(subject, 'file_record', return_value=dict(path=str(self.path), sha256='0'*64, size=1)):
            with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_capture_mismatch'): self.write()

    def test_invalid_json_and_budget_fail_before_creation(self):
        for value in (dict(n=float('nan')), dict(n=float('inf')), dict(n=(1, 2)), {1:'number', '1':'string'}):
            self.value = value
            with self.assertRaises((ValueError, TypeError, subject.GeneratedMetadataError)): self.write()
            self.assertFalse(self.path.exists())
        self.value = dict(payload='too large')
        with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_byte_budget'): self.write(maximum_bytes=1)
        self.assertFalse(self.path.exists())

    def test_outside_root_is_not_written(self):
        sub = self.root/'owned'; sub.mkdir()
        with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_output_scope'):
            subject.write_json_record(self.path, self.value, output_root=sub)
        self.assertFalse(self.path.exists())

    def test_existing_file_alias_is_not_followed(self):
        target = self.root/'source.json'; target.write_bytes(b'original')
        try: self.path.symlink_to(target)
        except OSError as error: self.skipTest(str(error))
        with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_output_alias'): self.write()
        self.assertEqual(target.read_bytes(), b'original')

    def test_alias_in_output_parent_is_not_followed(self):
        target = self.root/'real'; target.mkdir(); alias = self.root/'alias'
        try: alias.symlink_to(target, target_is_directory=True)
        except OSError as error: self.skipTest(str(error))
        with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_output_scope'):
            subject.write_json_record(alias/'result.json', self.value, output_root=self.root)
        self.assertFalse((target/'result.json').exists())

    def test_bad_capture_policy_is_rejected_before_creation(self):
        for kw in (dict(attempts=True), dict(attempts=7), dict(pause_seconds=float('nan')), dict(pause_seconds=3)):
            with self.assertRaisesRegex(subject.GeneratedMetadataError, 'generated_json_capture_policy'): self.write(**kw)
            self.assertFalse(self.path.exists())


if __name__ == '__main__':
    unittest.main()
