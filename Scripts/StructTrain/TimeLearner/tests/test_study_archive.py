"""Study identities, legacy isolation and real primary-byte restoration."""
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
import tempfile
import time
import unittest
import uuid

from .. import external_archive as archive
from .. import study_archive as study
from ..native_evidence import load
from ..portable_primary import create_native_bundle, restore_native_bundle


class StudyArchiveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.archive_id = str(uuid.uuid4())
        self.primary = study.initialize(self.base/'primary', study_id='dendr-timelearner2',
            archive_id=self.archive_id, storage_id=str(uuid.uuid4()), role='primary')
        self.replica = study.initialize(self.base/'replica', study_id='dendr-timelearner2',
            archive_id=self.archive_id, storage_id=str(uuid.uuid4()), role='replica')
        self.source = self.base/'trace'
        self.source.write_bytes(bytes(range(256))*100)

    def test_exact_store_deduplication_replica_and_context_required(self):
        reference = archive.store(self.source, self.primary)
        self.assertEqual(reference['schema_version'], 3)
        self.assertEqual(archive.store(self.source, self.primary), reference)
        self.assertEqual(archive.resolve(reference, self.primary).read_bytes(), self.source.read_bytes())
        for root in (None, self.primary.root):
            with self.subTest(root=root), self.assertRaisesRegex(ValueError, 'explicit_context_required'):
                archive.resolve(reference, root)
        receipt = study.replicate(reference, self.primary, self.replica)
        self.assertTrue(receipt['all_destinations_verified'])
        self.assertEqual(archive.resolve(reference, self.replica).read_bytes(), self.source.read_bytes())
        self.assertTrue(self.source.exists())

    def test_wrong_study_archive_storage_or_role_never_reads_or_writes(self):
        reference = archive.store(self.source, self.primary)
        for change in (dict(study_id='axone-timelearner'), dict(archive_id=str(uuid.uuid4())),
                       dict(storage_id=str(uuid.uuid4())), dict(role='replica')):
            wrong = replace(self.primary, **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                archive.resolve(reference, wrong)
            with self.assertRaises(ValueError):
                archive.store(self.source, wrong)

    def test_historical_root_cannot_be_adopted_or_used_as_new_study(self):
        historical = self.base/'historical'
        historical.mkdir()
        marker = dict(kind=archive.ARCHIVE_KIND, schema_version=1,
                      authoritative_root=archive.DEFAULT_ROOT)
        raw = json.dumps(marker).encode()
        (historical/'archive.root.json').write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'root_not_empty'):
            study.initialize(historical, study_id='dendr-timelearner2', archive_id=self.archive_id,
                             storage_id=str(uuid.uuid4()), role='primary')
        with self.assertRaises(ValueError):
            archive.store(self.source, replace(self.primary, root=historical))
        legacy = archive.store(self.source, historical)
        self.assertEqual(legacy['schema_version'], 1)
        self.assertEqual((historical/'archive.root.json').read_bytes(), raw)
        with self.assertRaisesRegex(ValueError, 'archive_root_identity_mismatch'):
            archive.resolve(legacy, self.primary.root)

    def test_mutated_marker_boolean_schema_and_corrupt_object_fail_closed(self):
        reference = archive.store(self.source, self.primary)
        marker = self.primary.root/'study.root.json'
        original = marker.read_bytes()
        value = json.loads(original)
        for change in (dict(schema_version=True), dict(storage_id=str(uuid.uuid4())),
                       dict(study_id='other-study')):
            marker.write_text(json.dumps({**value, **change}))
            with self.subTest(change=change), self.assertRaises(ValueError):
                archive.resolve(reference, self.primary)
        marker.write_bytes(original)
        target = archive.resolve(reference, self.primary)
        target.write_bytes(b'X'*reference['bytes'])
        with self.assertRaisesRegex(ValueError, 'archive_object_digest'):
            archive.store(self.source, self.primary)
        self.assertEqual(target.read_bytes(), b'X'*reference['bytes'])

    def test_reference_namespace_and_same_storage_replication_are_rejected(self):
        reference = archive.store(self.source, self.primary)
        for change in (dict(object='../trace'), dict(bytes=True),
                       dict(archive_id='not-a-uuid'), dict(archive_root=archive.DEFAULT_ROOT)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                archive.resolve({**reference, **change}, self.primary)
        with self.assertRaisesRegex(ValueError, 'replica_same_storage'):
            study.replicate(reference, self.primary,
                            replace(self.replica, storage_id=self.primary.storage_id))

    def test_declared_drive_alias_is_canonicalized_without_adopting_another_storage(self):
        alias = self.base/'mapped-drive-alias'
        actual = self.base/'canonical-provider-root'
        original_resolve = Path.resolve
        def mapped(path, strict=False):
            return actual if path == alias else original_resolve(path, strict=strict)
        with patch.object(Path, 'resolve', mapped):
            self.assertEqual(study._path(alias), actual)

    def test_real_native_bundle_and_json_sidecars_restore_with_explicit_context(self):
        package = self.base/'bundle'
        create_native_bundle({'signals.csv': self.source}, package, dictionary_bytes=8*1024**2)
        for name in ('primary.tar.xz', 'bundle.json'):
            path = package/name
            reference = archive.store(path, self.primary)
            path.with_name(path.name+'.archive.json').write_text(json.dumps(reference))
            path.unlink()
        with self.assertRaisesRegex(ValueError, 'explicit_context_required'):
            load(package/'bundle.json')
        self.assertEqual(load(package/'bundle.json', archive_root=self.primary)['kind'], 'compact_native_primary')
        restore_native_bundle(package/'bundle.json', self.base/'restored', archive_root=self.primary)
        self.assertEqual((self.base/'restored/signals.csv').read_bytes(), self.source.read_bytes())
        self.assertFalse((package/'primary.tar.xz').exists())

    def test_scoped_publication_requires_new_grant_and_exact_target_storage(self):
        from ..archive_batch_publication import publish
        source = self.base/'closed'
        source.mkdir()
        (source/'trace').write_bytes(self.source.read_bytes())
        import hashlib
        record = self.primary.reference(hashlib.sha256(self.source.read_bytes()).hexdigest(),
                                        self.source.stat().st_size)
        common = dict(kind='nmsdk_study_publication_grant', schema_version=3,
            study_id=self.primary.study_id, archive_id=self.primary.archive_id,
            target_storage_id=self.primary.storage_id, source_host='fixture',
            source_root=str(source), grant_id='fixture', expires_unix=time.time()+60,
            requires_foreign_writer_closure=True, maximum_source_bytes=1024**2,
            items=[dict(relative_path='trace', bytes=record['bytes'], sha256=record['sha256'])])
        for index,change in enumerate((dict(target_storage_id=self.replica.storage_id),
                dict(study_id='axone-timelearner'), dict(schema_version=2), {})):
            operation = self.primary.root/'operations'/str(index)
            operation.mkdir(parents=True)
            grant = operation/'grant.json'
            grant.write_text(json.dumps({**common, **change}))
            output = self.base/('publication-'+str(index))
            if change:
                with self.subTest(change=change), self.assertRaises(ValueError):
                    publish(grant, self.primary, source, output, source_host='fixture')
                self.assertFalse(output.exists())
            else:
                result = publish(grant, self.primary, source, output, source_host='fixture')
                self.assertEqual(result['objects'][0]['reference'], record)
                self.assertEqual(result['target_storage_id'], self.primary.storage_id)
                self.assertFalse(result['source_worker_closure_attested'])
                self.assertEqual((operation/'acknowledgement.json').read_bytes(),
                                 (output/'result.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
