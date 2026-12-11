"""Dispatch fixtures exercise routing only, never archive acceptance."""
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

path=Path(__file__).with_name('Seal-Server15Attempt.py')
spec=importlib.util.spec_from_file_location('archive_dispatch_under_test',path)
sealer=importlib.util.module_from_spec(spec);spec.loader.exec_module(sealer)


class NativeArchiveDispatch(unittest.TestCase):
    def route(self,kind,filename):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            (root/'result.json').write_text(json.dumps(dict(kind=kind)),encoding='utf-8')
            sentinel=dict(metadata_dispatch_fixture=True,scientific_acceptance_attested=False)
            contract=SimpleNamespace(terminal=Mock(return_value=sentinel))
            loader=SimpleNamespace(exec_module=Mock())
            with patch.object(importlib.util,'spec_from_file_location',return_value=SimpleNamespace(loader=loader)) as loading, \
                 patch.object(importlib.util,'module_from_spec',return_value=contract):
                result=sealer.terminal(root,'native')
            self.assertEqual(result,sentinel)
            self.assertEqual(Path(loading.call_args.args[1]).name,filename)
            loader.exec_module.assert_called_once_with(contract)
            contract.terminal.assert_called_once_with(root)

    def test_frozen_Evaluation_document_loaded_before_dispatch(self):
        self.route('axone_P8_frozen_Evaluation_case','p8_frozen_evaluation_archive.py')

    def test_original_local_cohort_document_loaded_before_dispatch(self):
        self.route('axone_P8_local_cohort_case','p8_cohort_case_archive.py')


if __name__=='__main__':unittest.main()
