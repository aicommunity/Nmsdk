"""Real byte roundtrips across primary/overflow roots and native bundle readers."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import external_archive as archive
from ..native_evidence import EvidenceError


class ExternalArchiveData2Test(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name); self.data = self.base/'disk2'; self.data.mkdir()
        self.marker = dict(kind=archive.DATA_KIND, schema_version=1, storage_id=archive.DATA_STORAGE_ID)
        (self.data/'data.root.json').write_text(json.dumps(self.marker))
        self.primary = self.base/'primary'; self.primary.mkdir()
        (self.primary/'archive.root.json').write_text(json.dumps(dict(kind=archive.ARCHIVE_KIND,
            schema_version=1, authoritative_root=archive.DEFAULT_ROOT)))
        environment = patch.dict(os.environ, {archive.ROOT_ENV: str(self.primary)})
        environment.start(); self.addCleanup(environment.stop)
        self.source = self.base/'source'; self.source.write_bytes(bytes(range(256))*21)

    @contextlib.contextmanager
    def configured(self):
        previous = os.environ.get(archive.DATA_ENV)
        os.environ[archive.DATA_ENV] = str(self.data)
        try:
            yield
        finally:
            if previous is None:
                os.environ.pop(archive.DATA_ENV, None)
            else:
                os.environ[archive.DATA_ENV] = previous

    def test_explicit_placement_roundtrip_deduplication_and_two_identities(self):
        original = self.source.read_bytes()
        a = archive.store(self.source, self.primary)
        b = archive.store_data2(self.source, self.data)
        self.assertEqual(a['schema_version'], 1); self.assertEqual(b['schema_version'], 2)
        self.assertEqual(a['sha256'], b['sha256']); self.assertNotEqual(a['object'], b['object'])
        self.assertEqual(archive.store_data2(self.source, self.data), b)
        self.assertEqual(archive.resolve(a, self.primary).read_bytes(), original)
        self.assertEqual(archive.resolve(b, data_root=self.data).read_bytes(), original)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse((self.data/'archive.root.json').exists())
        self.assertEqual(list((self.data/'archive/objects/sha256').glob('.incoming-*')), [])

    def test_primary_cannot_impersonate_data_volume_and_wrong_marker_is_rejected(self):
        with self.assertRaises((EvidenceError, FileNotFoundError)):
            archive.store_data2(self.source, self.primary)
        for change in ({'kind': archive.ARCHIVE_KIND}, {'storage_id': 'another-disk'}, {'schema_version': True}):
            with self.subTest(change=change):
                (self.data/'data.root.json').write_text(json.dumps({**self.marker, **change}))
                with self.assertRaisesRegex(EvidenceError, 'archive_data_root_identity_mismatch'):
                    archive.store_data2(self.source, self.data)
        self.assertFalse((self.data/'archive').exists())

    def test_unknown_storage_schema_and_path_traversal_fail_closed(self):
        record = archive.store_data2(self.source, self.data)
        for change, reason in [({'storage': {'kind': archive.DATA_KIND, 'storage_id': 'other'}}, 'archive_reference_storage'),
                               ({'object': '../source'}, 'archive_reference_object'),
                               ({'schema_version': 3}, 'archive_reference_schema'),
                               ({'bytes': True}, 'archive_reference_bytes'),
                               ({'archive_root': '/another/archive'}, 'archive_reference_root')]:
            with self.subTest(change=change), self.assertRaisesRegex(EvidenceError, reason):
                archive.resolve({**record, **change}, data_root=self.data)

    def test_corrupted_existing_object_is_not_replaced(self):
        record = archive.store_data2(self.source, self.data)
        p = archive.resolve(record, data_root=self.data); p.write_bytes(b'X'*record['bytes'])
        with self.assertRaisesRegex(EvidenceError, 'archive_object_digest'):
            archive.store_data2(self.source, self.data)
        self.assertEqual(p.read_bytes(), b'X'*record['bytes'])
        self.assertEqual(list((self.data/'archive/objects/sha256').glob('.incoming-*')), [])

    def test_source_change_never_publishes_a_reference(self):
        with patch.object(archive, '_sha', return_value='0'*64):
            with self.assertRaisesRegex(EvidenceError, 'archive_source_changed_during_copy'):
                archive.store_data2(self.source, self.data)
        self.assertEqual(list((self.data/'archive/objects/sha256').rglob('*')), [])

    def test_native_bundle_restore_reads_data2_sidecars_without_primary_mount(self):
        from ..portable_primary import create_native_bundle, restore_native_bundle
        bundle = self.base/'bundle'; create_native_bundle({'signals.csv': self.source}, bundle, dictionary_bytes=8*1024**2)
        for name in ['primary.tar.xz', 'bundle.json']:
            p = bundle/name; reference = archive.store_data2(p, self.data)
            p.with_name(p.name+'.archive.json').write_text(json.dumps(reference)); p.unlink()
        with self.configured():
            restore_native_bundle(bundle/'bundle.json', self.base/'restored')
        self.assertEqual((self.base/'restored/signals.csv').read_bytes(), self.source.read_bytes())
        self.assertFalse((bundle/'primary.tar.xz').exists())

    def test_explicit_materialization_refuses_a_different_existing_cache(self):
        record = archive.store_data2(self.source, self.data); target = self.base/'cache'/'model'
        archive.materialize(record, target, data_root=self.data)
        self.assertEqual(target.read_bytes(), self.source.read_bytes()); target.write_bytes(b'modified')
        with self.assertRaisesRegex(EvidenceError, 'archive_cache_collision'):
            archive.materialize(record, target, data_root=self.data)
        self.assertEqual(target.read_bytes(), b'modified')

    def test_explicit_primary_root_is_still_validated_for_a_data2_reference(self):
        record = archive.store_data2(self.source, self.data)
        self.assertEqual(archive.resolve(record, self.primary, data_root=self.data).read_bytes(), self.source.read_bytes())
        (self.primary/'archive.root.json').write_text('{"kind":"wrong"}')
        with self.assertRaisesRegex(EvidenceError, 'archive_root_identity_mismatch'):
            archive.resolve(record, self.primary, data_root=self.data)

    def test_unreachable_optional_primary_does_not_block_independent_data2(self):
        record = archive.store_data2(self.source, self.data)
        with patch.object(Path, 'exists', side_effect=PermissionError('optional SMB mount denied')):
            self.assertEqual(archive.resolve(record, data_root=self.data).read_bytes(), self.source.read_bytes())
            with self.assertRaises(PermissionError):
                archive.resolve(record, self.primary, data_root=self.data)

    def test_cli_placement_is_explicit_and_reader_verifies_the_same_bytes(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(archive.main(['--data-root', str(self.data), 'store-data2', str(self.source)]), 0)
        record = json.loads(output.getvalue()); reference = self.base/'reference.json'
        reference.write_text(json.dumps(record)); output = io.StringIO()
        with contextlib.redirect_stdout(output):
            archive.main(['--data-root', str(self.data), 'verify', str(reference)])
        self.assertEqual(Path(json.loads(output.getvalue())['verified_path']).read_bytes(), self.source.read_bytes())
        with self.assertRaisesRegex(EvidenceError, 'archive_data2_requires_data_root_option'):
            archive.main(['--root', str(self.primary), 'store-data2', str(self.source)])
        with self.assertRaisesRegex(EvidenceError, 'archive_data2_option_not_supported_for_action'):
            archive.main(['--data-root', str(self.data), 'store', str(self.source)])


if __name__ == '__main__':
    unittest.main()
