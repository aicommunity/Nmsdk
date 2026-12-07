"""The actual Windows producer writes CRLF; no byte normalization is applied."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from portable_git_scope import shallow_boundary


class Shallow(unittest.TestCase):
    head='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
    def test_exact_lf_is_accepted(self):
        self.assertEqual(shallow_boundary((self.head+'\n').encode(),self.head)['line_ending'],'LF')
    def test_exact_crlf_is_accepted_without_rewriting(self):
        raw=(self.head+'\r\n').encode();value=shallow_boundary(raw,self.head)
        self.assertEqual(value['line_ending'],'CRLF');self.assertEqual(value['raw_record']['sha256'],hashlib.sha256(raw).hexdigest())
    def test_real_windows_write_text_producer_is_accepted(self):
        self.assertEqual(os.name,'nt')
        with tempfile.TemporaryDirectory(dir=os.environ['AXONE_PORTABLE_FIXTURE_ROOT']) as directory:
            path=Path(directory)/'shallow';path.write_text(self.head+'\n',encoding='ascii')
            raw=path.read_bytes();self.assertEqual(len(raw),42)
            self.assertEqual(shallow_boundary(raw,self.head)['line_ending'],'CRLF');self.assertEqual(path.read_bytes(),raw)
    def test_another_head_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'portable_shallow_boundary'):shallow_boundary(('0'*40+'\r\n').encode(),self.head)
    def test_bom_extra_heads_and_missing_newline_are_rejected(self):
        for raw in (self.head.encode(),b'\xef\xbb\xbf'+(self.head+'\n').encode(),(self.head+'\n'+self.head+'\n').encode()):
            with self.subTest(raw=raw),self.assertRaisesRegex(ValueError,'portable_shallow_boundary'):shallow_boundary(raw,self.head)


if __name__=='__main__':unittest.main()
