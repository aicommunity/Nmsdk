"""Producer/restore regressions for the observed fresh CIFS inventory failure."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import generated_metadata, portable_primary
from ..runtime import file_record


class BundleMetadataCaptureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve(strict=True)
        self.source = self.root/'source.json'
        self.source.write_bytes(b'{"kind":"retained-source","value":17}\n')
        self.before = file_record(self.source)

    def test_created_inventory_settles_and_both_schema_roundtrips_preserve_sources(self):
        for deduplicate in (False, True):
            with self.subTest(deduplicate=deduplicate):
                output = self.root/('packed-'+str(deduplicate))
                manifest = output/'bundle.json'
                calls = []

                def capture(path):
                    self.assertEqual(path, manifest)
                    calls.append(path)
                    if len(calls) == 1:
                        raise RuntimeError('file changed during provenance capture: '+str(path))
                    return file_record(path)

                with patch.object(generated_metadata, 'file_record', side_effect=capture), \
                     patch.object(generated_metadata.time, 'sleep') as sleep:
                    body = portable_primary.create_native_bundle(
                        {'first.json':self.source, 'second.json':self.source}, output,
                        dictionary_bytes=8*1024**2, deduplicate_content=deduplicate)
                self.assertEqual(len(calls), 2)
                sleep.assert_called_once()
                self.assertEqual(manifest.read_bytes(), (json.dumps(body, indent=2)+'\n').encode('utf-8'))
                restored = self.root/('restored-'+str(deduplicate))
                proof = portable_primary.restore_native_bundle(manifest, restored)
                self.assertEqual(proof['retained_regular_files'], 2)
                for name in ('first.json', 'second.json'):
                    self.assertEqual((restored/name).read_bytes(), self.source.read_bytes())
                self.assertFalse(proof['native_execution_attested'])
                self.assertEqual(file_record(self.source), self.before)

    def test_mutated_inventory_is_not_adopted_as_metadata_settling(self):
        output = self.root/'packed'

        def capture(path):
            path.write_bytes(b'{"changed":true}\n')
            raise RuntimeError('file changed during provenance capture: '+str(path))

        with patch.object(generated_metadata, 'file_record', side_effect=capture), \
             patch.object(generated_metadata.time, 'sleep') as sleep:
            with self.assertRaisesRegex(generated_metadata.GeneratedMetadataError,
                                        'generated_json_bytes_changed'):
                portable_primary.create_native_bundle({'source.json':self.source}, output,
                                                       dictionary_bytes=8*1024**2)
        sleep.assert_not_called()
        self.assertEqual((output/'bundle.json').read_bytes(), b'{"changed":true}\n')
        self.assertEqual(file_record(self.source), self.before)

    def test_source_capture_failure_is_never_retried_or_reclassified(self):
        message = 'file changed during provenance capture: '+str(self.source)
        output = self.root/'packed'
        with patch.object(portable_primary, '_sha', side_effect=RuntimeError(message)) as capture, \
             patch.object(generated_metadata.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'file changed during provenance capture'):
                portable_primary.create_native_bundle({'source.json':self.source}, output,
                                                       dictionary_bytes=8*1024**2)
        self.assertEqual(capture.call_count, 1)
        sleep.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual(file_record(self.source), self.before)

    def test_other_path_error_is_not_treated_as_own_inventory_metadata(self):
        message = 'file changed during provenance capture: '+str(self.root/'other.json')
        with patch.object(generated_metadata, 'file_record', side_effect=RuntimeError(message)) as capture, \
             patch.object(generated_metadata.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'other.json'):
                portable_primary.create_native_bundle({'source.json':self.source}, self.root/'packed',
                                                       dictionary_bytes=8*1024**2)
        self.assertEqual(capture.call_count, 1)
        sleep.assert_not_called()
        self.assertEqual(file_record(self.source), self.before)
