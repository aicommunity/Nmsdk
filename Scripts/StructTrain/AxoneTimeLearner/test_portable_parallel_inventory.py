"""Real file and mutation faults for the service inventory; no neuron fixtures."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import portable_parallel_inventory as p
import portable_readiness21 as original


class Inventory(unittest.TestCase):
    def setUp(self):
        self.fixtures=Path(os.environ['AXONE_PORTABLE_FIXTURE_ROOT']).resolve(strict=True)
        self.root=Path(tempfile.mkdtemp(prefix='parallel-inventory-',dir=self.fixtures))
        self.addCleanup(self.cleanup)
    def cleanup(self):
        self.assertEqual(self.root.resolve().parent,self.fixtures)
        self.assertTrue(self.root.name.startswith('parallel-inventory-'))
        shutil.rmtree(p.io_path(self.root))
    def put(self,name,data=b'fixture'):
        path=p.io_path(self.root/name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);return path
    def test_exact_bytes_match_the_original_serial_inventory(self):
        for i in range(64):self.put('nested-'+str(i%7)+'/data-'+str(i),bytes(range(i)))
        self.assertEqual(p.inventory(self.root),original.inventory(self.root))
    def test_empty_files_are_retained(self):
        self.put('empty',b'');self.assertEqual(p.inventory(self.root)['empty'],dict(bytes=0,sha256=hashlib.sha256(b'').hexdigest()))
    def test_functional_mode_excludes_only_git_components(self):
        for name in ('source','.git/config','module/.git/HEAD','module/working','git.txt'):self.put(name)
        self.assertEqual(set(p.inventory(self.root,functional_only=True)),{'source','module/working','git.txt'})
        self.assertEqual(len(p.inventory(self.root)),5)
    def test_byte_budget_prevents_hashing(self):
        self.put('file',b'12345')
        with mock.patch.object(p,'digest',side_effect=AssertionError('hash started')):
            with self.assertRaisesRegex(ValueError,'budget'):p.inventory(self.root,maximum_bytes=4)
    def test_member_budget_prevents_hashing(self):
        self.put('one');self.put('two')
        with mock.patch.object(p,'digest',side_effect=AssertionError('hash started')):
            with self.assertRaisesRegex(ValueError,'budget'):p.inventory(self.root,maximum_members=1)
    def test_changed_file_is_rejected(self):
        path=self.put('mutable',b'old');expected=p.scan(self.root)['mutable'];path.write_bytes(b'changed-size')
        with self.assertRaisesRegex(ValueError,'changed_before_hash'):p.digest(path,expected)
    def test_disappeared_file_is_not_dropped(self):
        path=self.put('gone');expected=p.scan(self.root)['gone'];path.unlink()
        with self.assertRaises(FileNotFoundError):p.digest(path,expected)
    def test_mutation_during_open_read_is_rejected(self):
        path=self.put('mutable',b'old');expected=p.scan(self.root)['mutable'];real=p.hashlib.file_digest
        def mutate(stream,algorithm):
            result=real(stream,algorithm);path.write_bytes(b'new-size');return result
        with mock.patch.object(p.hashlib,'file_digest',side_effect=mutate):
            with self.assertRaisesRegex(ValueError,'changed_open_file'):p.digest(path,expected)
    def test_added_namespace_member_is_rejected(self):
        self.put('original');real=p.digest
        def mutate(path,expected):
            row=real(path,expected);self.put('added');return row
        with mock.patch.object(p,'digest',side_effect=mutate):
            with self.assertRaisesRegex(ValueError,'namespace_changed'):p.inventory(self.root,workers=1)
    def test_windows_reparse_is_rejected_before_hashing(self):
        target=self.root.parent/(self.root.name+'-outside');target.mkdir();self.addCleanup(target.rmdir)
        os.symlink(target,self.root/'link',target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'entry_reparse'):p.inventory(self.root)
    def test_long_windows_paths_keep_exact_bytes(self):
        self.assertEqual(os.name,'nt','server Windows fixture required')
        name='/'.join('long-path-'+str(i)+'x'*35 for i in range(7))+'/empty'
        path=self.put(name,b'long-windows-path');self.assertGreater(len(str(path)),300)
        self.assertEqual(p.inventory(self.root)[name]['sha256'],hashlib.sha256(b'long-windows-path').hexdigest())
    def test_invalid_thread_counts_are_rejected(self):
        for workers in (0,True,17):
            with self.subTest(workers=workers),self.assertRaisesRegex(ValueError,'workers'):p.inventory(self.root,workers=workers)


if __name__=='__main__':unittest.main()
