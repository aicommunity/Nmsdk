"""Study initialization and optional replica admission, without Native models."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import uuid

from .. import dendr_study as study


class DendrStudyStorageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.configuration = dict(kind='dendr_timelearner2_storage_configuration', schema_version=1,
            study_id=study.STUDY_ID, archive_id=str(uuid.uuid4()), locations={
                role:dict(root=str(self.base/role), storage_id=str(uuid.uuid4()),
                          volume_evidence=dict(provider='fixture-'+role, volume_serial=role))
                for role in ('primary', 'replica')})

    def test_initialized_roots_can_be_verified_again_and_exact_bytes_replicated(self):
        with patch.object(study.shutil, 'disk_usage', return_value=SimpleNamespace(free=100*1024**3)):
            first = study.initialize_storage(self.configuration)
            second = study.initialize_storage(self.configuration)
            self.assertEqual(first, second)
            source = self.base/'trace'
            source.write_bytes(b'actual source\r\n')
            result = study.storage_roundtrip(self.configuration, source)
        self.assertEqual(result['replica']['status'], 'verified')
        self.assertEqual(result['native_calls'], 0)
        self.assertTrue(source.exists())

    def test_replica_low_space_is_deferred_but_primary_low_space_refuses(self):
        enough = SimpleNamespace(free=100*1024**3)
        low = SimpleNamespace(free=study.DISK_FLOOR_BYTES)
        with patch.object(study.shutil, 'disk_usage', side_effect=[enough, low]):
            result = study.initialize_storage(self.configuration)
        self.assertEqual(result['locations']['replica']['status'], 'deferred_low_space')
        self.assertFalse((self.base/'replica').exists())
        with patch.object(study.shutil, 'disk_usage', return_value=low):
            with self.assertRaisesRegex(ValueError, 'primary_storage_disk_floor'):
                study.initialize_storage(self.configuration)

    def test_same_volume_alias_and_changed_storage_cannot_be_adopted(self):
        duplicate = deepcopy(self.configuration)
        duplicate['locations']['replica']['volume_evidence'] = duplicate['locations']['primary']['volume_evidence']
        with self.assertRaisesRegex(ValueError, 'replica_volume_not_distinct'):
            study.contexts(duplicate)
        with patch.object(study.shutil, 'disk_usage', return_value=SimpleNamespace(free=100*1024**3)):
            study.initialize_storage(self.configuration)
            changed = deepcopy(self.configuration)
            changed['locations']['primary']['storage_id'] = str(uuid.uuid4())
            with self.assertRaisesRegex(ValueError, 'root_identity_mismatch'):
                study.initialize_storage(changed)

    def test_unavailable_optional_replica_preserves_primary_object(self):
        enough = SimpleNamespace(free=100*1024**3)
        with patch.object(study.shutil, 'disk_usage', side_effect=[enough, OSError('replica offline')]):
            result = study.initialize_storage(self.configuration)
        self.assertEqual(result['locations']['replica']['status'], 'deferred_unavailable')
        source = self.base/'trace'
        source.write_bytes(b'closed data')
        with patch.object(study.shutil, 'disk_usage', side_effect=[enough, OSError('replica offline')]):
            result = study.storage_roundtrip(self.configuration, source)
        self.assertEqual(result['replica']['status'], 'deferred_unavailable')
        self.assertTrue(Path(result['primary_verified_path']).is_file())
        self.assertEqual(result['source_files_deleted'], 0)

    def test_primary_floor_is_checked_before_copy_even_after_initialization(self):
        with patch.object(study.shutil, 'disk_usage', return_value=SimpleNamespace(free=100*1024**3)):
            study.initialize_storage(self.configuration)
        source = self.base/'trace'
        source.write_bytes(b'new bytes')
        with patch.object(study.shutil, 'disk_usage', return_value=SimpleNamespace(free=study.DISK_FLOOR_BYTES)):
            with self.assertRaisesRegex(ValueError, 'primary_storage_disk_floor'):
                study.storage_roundtrip(self.configuration, source)
        self.assertEqual(list((self.base/'primary/objects').rglob('*')), [])


if __name__ == '__main__':
    unittest.main()
