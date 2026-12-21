import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from .. import compare_displaced
from ..compare_c27r import identity


class FrozenTests(unittest.TestCase):
    def test_require_exact_source(self):
        with TemporaryDirectory() as name:
            folder=Path(name)
            f=folder/'training.json'
            f.write_bytes(b'old')
            hashes={'C27/training.json':hashlib.sha256(b'old').hexdigest()}
            identity(folder,[f.name],hashes)
            f.write_bytes(b'changed')
            with self.assertRaises(ValueError):identity(folder,[f.name],hashes)

    def test_wrong_task(self):
        with self.assertRaisesRegex(ValueError,'repeat task'):
            compare_displaced.repeated(Path('D427/C27'),Path('.'),'C30')
        with self.assertRaisesRegex(ValueError,'repeat task'):
            compare_displaced.repeated(Path('D427/C29'),Path('.'),'C29')

    def test_changed_seal(self):
        with patch.object(compare_displaced,'sealed',side_effect=['a','b']):
            with self.assertRaisesRegex(ValueError,'repeat task'):
                compare_displaced.repeated(Path('D427/C27'),Path('.'),'C27')
