"""Synthetic dependency guards; no real models, primary data or claims."""
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest

import main_evaluation_input_contract as contract


class InputContract(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.source=Path(self.tmp.name)
        self.recipe=dict(source_records=[])
        for name in contract.REQUIRED:
            p=self.source/name;p.parent.mkdir(parents=True,exist_ok=True)
            raw=('"""synthetic '+name+' fixture"""\n').encode();p.write_bytes(raw)
            self.recipe['source_records'].append(dict(workspace_path=name,canonical_lf_bytes=len(raw),
                canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))

    def test_exact_dependencies(self):
        self.assertEqual(contract.verify(self.recipe,self.source),self.recipe['source_records'])

    def test_missing_dependency(self):
        for name in contract.REQUIRED:
            with self.subTest(name=name):
                value=deepcopy(self.recipe);value['source_records']=[r for r in value['source_records']if r['workspace_path']!=name]
                with self.assertRaisesRegex(ValueError,'missing_or_duplicate'):contract.verify(value,self.source)

    def test_duplicate_dependency(self):
        self.recipe['source_records'].append(deepcopy(self.recipe['source_records'][0]))
        with self.assertRaisesRegex(ValueError,'missing_or_duplicate'):contract.verify(self.recipe,self.source)

    def test_changed_helper(self):
        (self.source/contract.REQUIRED[0]).write_bytes(b'changed\n')
        with self.assertRaisesRegex(ValueError,'source_changed'):contract.verify(self.recipe,self.source)

    def test_invalid_fingerprint(self):
        self.recipe['source_records'][0]['canonical_lf_sha256']='bad'
        with self.assertRaisesRegex(ValueError,'invalid_record'):contract.verify(self.recipe,self.source)

    def test_changed_declared_size(self):
        self.recipe['source_records'][0]['canonical_lf_bytes']+=1
        with self.assertRaisesRegex(ValueError,'source_changed'):contract.verify(self.recipe,self.source)


if __name__=='__main__':unittest.main()
