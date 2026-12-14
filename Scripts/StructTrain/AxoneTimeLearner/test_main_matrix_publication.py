"""Publication metadata guards only; these tests do not attest a neural run."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_matrix_publication as pub


class MainMatrixPublication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        source=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']).resolve(strict=True)
        cls.index=pub.read(source/pub.INDEX);cls.index['runtime_execution_allowed']=True
        cls.index['protocol_id']='P4-main-axone-training-v3'
        for key,value in cls.index['configurations'].items():
            value['workspace_path']=pub.BASE+'P4/main-axone-training-v3/'+key+'.json'

    def test_exact_five_span_260_index(self):
        names=pub.expected_names(self.index)
        self.assertEqual(len(names),262)
        self.assertEqual({int(key.split('_')[1][4:]) for key in self.index['configurations']},{25,50,100,200,480})

    def test_unbound_index_is_rejected(self):
        value=deepcopy(self.index);value['runtime_execution_allowed']=False
        with self.assertRaisesRegex(ValueError,'bound_index'):pub.expected_names(value)

    def test_259_index_is_rejected(self):
        value=deepcopy(self.index);value['configurations'].pop(next(iter(value['configurations'])))
        with self.assertRaisesRegex(ValueError,'260_conditions'):pub.expected_names(value)

    def test_dendritic_method_cannot_enter_active_publication(self):
        value=deepcopy(self.index);key=next(iter(value['configurations']))
        value['configurations']['classic_'+key[6:]]=value['configurations'].pop(key)
        with self.assertRaisesRegex(ValueError,'condition_id'):pub.expected_names(value)

    def test_condition_path_cannot_be_substituted(self):
        value=deepcopy(self.index);key=next(iter(value['configurations']))
        value['configurations'][key]['workspace_path']=pub.BASE+'P4/unrelated.json'
        with self.assertRaisesRegex(ValueError,'configuration_path'):pub.expected_names(value)

    def test_equal_count_does_not_allow_different_seed_coverage(self):
        value=deepcopy(self.index);key=next(k for k in value['configurations'] if 'hetero_s00' in k)
        replacement=key.replace('hetero_s00','hetero_s99')
        item=value['configurations'].pop(key);item['workspace_path']=pub.BASE+'P4/main-axone-training-v3/'+replacement+'.json'
        value['configurations'][replacement]=item
        with self.assertRaisesRegex(ValueError,'condition_set'):pub.expected_names(value)

    def test_source_code_change_rejects_publication(self):
        names=pub.expected_names(self.index);bin_names={n[4:] for n in names}
        with self.assertRaisesRegex(ValueError,'code_changed'):
            pub.check_changes(['Bin','Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'],bin_names,names)

    def test_only_bin_and_compact_research_docs_are_accepted(self):
        names=pub.expected_names(self.index)
        pub.check_changes(['Bin','Docs/StructTrain/AxoneTimeLearner/Publication.ru.md'],{n[4:] for n in names},names)

    def test_extra_bin_file_rejects_publication(self):
        names=pub.expected_names(self.index)
        with self.assertRaisesRegex(ValueError,'bin_changes'):
            pub.check_changes(['Bin'],{n[4:] for n in names}|{'Configs/unregistered.json'},names)

    def test_missing_bin_file_rejects_publication(self):
        names=pub.expected_names(self.index);changed={n[4:] for n in names};changed.pop()
        with self.assertRaisesRegex(ValueError,'bin_changes'):pub.check_changes(['Bin'],changed,names)

    def test_script_hidden_in_docs_is_rejected(self):
        names=pub.expected_names(self.index)
        with self.assertRaisesRegex(ValueError,'code_changed'):
            pub.check_changes(['Bin','Docs/StructTrain/AxoneTimeLearner/run.py'],{n[4:] for n in names},names)

    def test_escaping_members_are_rejected(self):
        for value in ('../outside','C:/outside','Bin\\file.json','/Bin/file','Bin/../file','Bin//file','./Bin/file'):
            with self.subTest(value=value),self.assertRaises(ValueError):pub.member(value)

    def test_revision_requires_full_lowercase_sha(self):
        for value in ('a'*8,'A'*40,'g'*40,'a'*39+'\n',None):
            with self.subTest(value=value),self.assertRaises(ValueError):pub.revision(value)

    def test_one_byte_change_changes_published_identity(self):
        self.assertNotEqual(pub.record(b'{"isi":0.01}\n'),pub.record(b'{"isi":0.02}\n'))

    def test_changed_request_rejected_before_fetch(self):
        base=Path(os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT']).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix='publication-unit-',dir=base) as temp:
            root=Path(temp);request=root/'request.json';request.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'request_changed'):
                pub.verify(root,request,root/'absent-publication.json','a'*64,root/'out.json')
            self.assertFalse((root/'out.json').exists())

    def test_metadata_output_is_exclusive(self):
        base=Path(os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT']).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix='publication-unit-',dir=base) as temp:
            path=Path(temp)/'record.json';pub.write_new(path,{'models_executed':False})
            with self.assertRaises(FileExistsError):pub.write_new(path,{'models_executed':True})
            self.assertFalse(json.loads(path.read_bytes())['models_executed'])


if __name__=='__main__':unittest.main(verbosity=2)
