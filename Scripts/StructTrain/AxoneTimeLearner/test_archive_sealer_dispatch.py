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
    def route(self,kind,filename,**fields):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            (root/'result.json').write_text(json.dumps(dict(kind=kind,**fields)),encoding='utf-8')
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

    def test_standalone_frozen480_keeps_its_own_contract(self):
        self.route('axone_P8_frozen480_Evaluation_case','p8_frozen480_archive.py')

    def test_explicit_MINIPC_activity_uses_peer_contract(self):
        self.route('axone_P8_activity_case','p8_activity_peer_archive.py',execution_node='MINIPC')

    def test_default_AQUA_activity_and_probe_keep_original_contract(self):
        self.route('axone_P8_activity_case','p8_activity_case_archive.py')
        self.route('axone_P8_activity_archive_probe','p8_activity_case_archive.py')

    def test_unknown_activity_node_refused_before_contract_loading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for kind,node,reason in [('axone_P8_activity_case','undeclared','unsupported_activity_execution_node'),
                                     ('axone_P8_activity_archive_probe','MINIPC','unsupported_activity_probe_node')]:
                (root/'result.json').write_text(json.dumps(dict(kind=kind,execution_node=node)),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,reason):sealer.terminal(root,'native')

    def test_original_local_cohort_document_loaded_before_dispatch(self):
        self.route('axone_P8_local_cohort_case','p8_cohort_case_archive.py')

    def test_explicit_peer_TrainCal_scopes(self):
        for scope,filename in (
            ('P8_first_private_span50_TrainCal','p8_peer_traincal_archive.py'),
            ('P8_first_private_span100_TrainCal','p8_peer_traincal100_archive.py'),
            ('P8_first_private_span480_TrainCal_MINIPC','p8_minipc_traincal480_archive.py')):
            with self.subTest(scope=scope):
                self.route('axone_windows_peer_p8_traincal_native_gate',filename,execution_scope=scope)

    def test_unknown_peer_scope_refused_before_contract_loading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            (root/'result.json').write_text(json.dumps(dict(kind='axone_windows_peer_p8_traincal_native_gate',
                execution_scope='undeclared')),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'unsupported_peer_TrainCal_archive_scope'):
                sealer.terminal(root,'native')


if __name__=='__main__':unittest.main()
