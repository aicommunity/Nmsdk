"""Context faults use private source copies; no model, Native or old mutation."""
import copy
import os
from pathlib import Path
import shutil
import sys
import unittest
import p8_interleaved_reader_context as loader
from p8_peer_closed_transport import read


class FrozenContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ['AXONE_READER646_CONTEXT']).resolve(strict=True)
        cls.records=read(cls.root/'module-inventory.json')['records']
        cls.controls=Path(os.environ['AXONE_READER646_CONTROLS']).resolve(strict=True)

    def refuse(self,directory,records):
        before=sys.modules.get('p8_scientific_parent_reading')
        with self.assertRaises((ValueError,FileNotFoundError)):loader.load_reader_context(directory,records)
        self.assertIs(sys.modules.get('p8_scientific_parent_reading'),before)

    def variant(self,name):
        target=self.controls/name;target.mkdir(exist_ok=False)
        for path in (self.root/'modules').iterdir():shutil.copyfile(path,target/path.name)
        return target

    def test_missing_inventory_member(self):
        records=copy.deepcopy(self.records);records.pop('p8_interleaved_parent_reading.py')
        self.refuse(self.root/'modules',records)

    def test_wrong_code_hash_before_any_import(self):
        records=copy.deepcopy(self.records);records['p8_interleaved_parent_reading.py']['sha256']='0'*64
        self.refuse(self.root/'modules',records)

    def test_extra_source_file_not_ignored(self):
        target=self.variant('extra-file');(target/'injected.py').write_bytes(b'raise RuntimeError("never import")\n')
        self.refuse(target,self.records)

    def test_missing_actual_file(self):
        target=self.variant('missing-file');(target/'p8_interleaved_parent_reading.py').unlink()
        self.refuse(target,self.records)

    def test_tampered_actual_source(self):
        target=self.variant('tampered-file');(target/'p8_interleaved_parent_reading.py').write_bytes(b'raise RuntimeError("never import")\n')
        self.refuse(target,self.records)

    def test_inventory_path_escape_not_followed(self):
        records=copy.deepcopy(self.records);records['../escape.py']=records.pop('p8_interleaved_parent_reading.py')
        self.refuse(self.root/'modules',records)


if __name__=='__main__':unittest.main()