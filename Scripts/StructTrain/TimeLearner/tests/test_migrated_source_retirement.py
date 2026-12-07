import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import os
import stat

from Scripts.StructTrain.TimeLearner.migrated_source_retirement import (
    member_path, retire_members,
)
from Scripts.StructTrain.TimeLearner.external_archive import _native_path


class MigratedSourceRetirementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / 'case'
        self.root.mkdir()
        self.members = {}

    def tearDown(self):
        self.temp.cleanup()

    def add(self, name, data=b'original'):
        path = _native_path(self.root / name, long_descendants=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.members['case/' + name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        return path

    def retire(self, **kw):
        return retire_members(roots={'case': str(self.root)}, members=self.members,
                              allowed_roots=[self.base], journal=self.base / 'journal.jsonl',
                              is_tracked=kw.pop('is_tracked', lambda _: False), **kw)

    def test_only_matching_member_removed_and_retry_is_idempotent(self):
        self.add('response.dat')
        extra = self.root / 'not_archived.dat'
        extra.write_bytes(b'new')
        self.assertEqual(self.retire()['deleted_files'], 1)
        self.assertTrue(extra.exists())
        second = self.retire()
        self.assertEqual(second['deleted_files'], 0)
        self.assertEqual(second['missing'], 1)
        records = [json.loads(s) for s in (self.base / 'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual([r['action'] for r in records], ['unlink_intent', 'unlinked'])

    def test_changed_source_retained_even_if_size_matches(self):
        path = self.add('response.dat', b'old')
        path.write_bytes(b'new')
        result = self.retire()
        self.assertEqual(result['retained']['changed_since_archive'], 1)
        self.assertEqual(path.read_bytes(), b'new')

    def test_tracked_and_protected_files_remain(self):
        tracked = self.add('tracked.json')
        protected = self.add('protected/results.dat')
        result = self.retire(is_tracked=lambda p: p.name == 'tracked.json',
                             protected_roots=[self.root / 'protected'])
        self.assertEqual(result['deleted_files'], 0)
        self.assertTrue(tracked.exists())
        self.assertTrue(protected.exists())

    def test_source_needs_published_preservation(self):
        source = self.add('worker.py', b'print(1)')
        self.assertEqual(self.retire()['deleted_files'], 0)
        digest = self.members['case/worker.py']['sha256']
        self.assertEqual(self.retire(preserved_sources=frozenset({digest}))['deleted_files'], 1)
        self.assertFalse(source.exists())

    def test_traversal_and_outside_root_rejected(self):
        for name in ('../escape', '/absolute', 'x\\y', 'x:y'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                member_path(self.root, name, [self.base])
        with self.assertRaises(ValueError):
            member_path(self.base.parent / 'outside', 'response.dat', [self.base])

    def test_directory_alias_cannot_delete_target(self):
        outside = self.base / 'outside'
        outside.mkdir()
        target = outside / 'unique.dat'
        target.write_bytes(b'original')
        try:
            (self.root / 'alias').symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest('directory symlink creation unavailable for this account')
        self.members['case/alias/unique.dat'] = dict(bytes=8, sha256=hashlib.sha256(b'original').hexdigest())
        self.assertEqual(self.retire()['deleted_files'], 0)
        self.assertEqual(target.read_bytes(), b'original')

    def test_long_windows_member_is_not_mistaken_for_missing(self):
        name = '/'.join(['deep-path-for-replay'] * 12) + '/response.dat'
        path = self.add(name)
        result = self.retire()
        self.assertEqual(result['deleted_files'], 1, result)
        self.assertFalse(path.exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows read-only attribute semantics')
    def test_readonly_cleanup_requires_explicit_opt_in(self):
        path = self.add('readonly.dat')
        path.chmod(stat.S_IREAD)
        try:
            self.assertEqual(self.retire()['deleted_files'], 0)
            self.assertTrue(path.exists())
            self.assertEqual(self.retire(clear_readonly=True)['deleted_files'], 1)
            self.assertFalse(path.exists())
        finally:
            if path.exists():
                path.chmod(stat.S_IWRITE | stat.S_IREAD)


if __name__ == '__main__':
    unittest.main()
