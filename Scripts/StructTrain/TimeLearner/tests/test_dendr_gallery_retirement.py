"""Destructive gallery admission checks against real temporary file trees."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from Scripts.StructTrain.TimeLearner.dendr_gallery_retirement import verify_tree,confined
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class GalleryRetirement(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='dendr2-gallery-retirement-test-')
        self.root=Path(self.temporary.name).resolve(strict=True)
        self.assertEqual(self.root.parent,Path(tempfile.gettempdir()).resolve(strict=True))
        self.source=self.root/'source';self.source.mkdir()
        self.path=self.source/'figures';self.path.mkdir()
        (self.path/'batch').mkdir();(self.path/'batch/image.png').write_bytes(b'retained original')
        self.expected={'batch/image.png':dict(bytes=17,sha256=hashlib.sha256(b'retained original').hexdigest())}

    def tearDown(self):
        # Verify the exact named temporary target before recursive library cleanup.
        self.assertEqual(self.root.parent,Path(tempfile.gettempdir()).resolve(strict=True))
        self.assertTrue(self.root.name.startswith('dendr2-gallery-retirement-test-'))
        self.temporary.cleanup()

    def test_exact_bytes_are_admitted(self):
        r=verify_tree(self.path,self.expected)
        self.assertEqual((r['bytes'],r['files']),(17,1))
        confined(self.path,self.source,self.root/'publication')

    def test_changed_bytes_and_unknown_files_prevent_admission(self):
        (self.path/'batch/image.png').write_bytes(b'changed original!')
        with self.assertRaisesRegex(EvidenceError,'bytes_changed'):verify_tree(self.path,self.expected)
        (self.path/'extra.txt').write_bytes(b'unknown')
        with self.assertRaisesRegex(EvidenceError,'file_inventory'):verify_tree(self.path,self.expected)

    def test_unknown_empty_directory_is_not_silently_removed(self):
        (self.path/'unknown').mkdir()
        with self.assertRaisesRegex(EvidenceError,'unknown_directory'):verify_tree(self.path,self.expected)

    def test_unknown_delete_target_rejected_before_path_resolution(self):
        with self.assertRaisesRegex(EvidenceError,'delete_scope'):
            confined(self.root/'sdk',self.source,self.root/'publication')

    def test_file_and_directory_aliases_are_rejected(self):
        for directory in (False,True):
            alias=self.path/('directory-alias' if directory else 'file-alias')
            target=self.root if directory else self.path/'batch/image.png'
            try:alias.symlink_to(target,target_is_directory=directory)
            except OSError as e:self.skipTest('Host cannot create test symbolic links: '+str(e))
            with self.assertRaisesRegex(EvidenceError,'member_alias'):verify_tree(self.path,self.expected)
            alias.unlink()
