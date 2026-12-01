"""Publication contracts only; metadata fixtures attest no neural execution."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_group_matrix_publication as pub
import main_matrix_publication as legacy


class MainGroupPublication(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.root='a'*40;self.case='axone_span25_c25pf_ns_canonical_b128'
        self.config={'kind':'axone_main_training_configuration','id':self.case,'runtime_execution_allowed':True,
            'binding_source_commit':self.root,'binding_version':3,'group_resource_profile':pub.PROFILE,
            'execution_limits':{'maximum_memory_bytes':1024**3},'group_control_admission':{
                'kind':'axone_main_group_control_admission','current_root_commit':self.root,'workers':10,'windows':99,
                'models_executed_by_verifier':False,'control_pointer':{'path':pub.CONTROL_POINTER,'bytes':1000,'sha256':'b'*64}}}
        self.mode={'execution_mode':pub.MODE,'native_workers':10,'reader_parallelism':1}

    def check(self):pub.group_configuration(self.config,self.root,self.case)

    def test_exact_five_span_260_index_still_requires_262_files(self):
        source=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']);index=pub.read(source/pub.INDEX)
        index['runtime_execution_allowed']=True;index['protocol_id']='P4-main-axone-training-v3'
        for key,row in index['configurations'].items():row['workspace_path']=pub.BASE+'P4/main-axone-training-v3/'+key+'.json'
        self.assertEqual(len(pub.expected_names(index)),262)
        self.assertEqual({int(i.split('_')[1][4:]) for i in index['configurations']},{25,50,100,200,480})

    def test_group_binding_metadata_with_one_gib_is_accepted_as_metadata_only(self):
        self.assertIsNone(self.check())

    def test_old_four_gib_configuration_is_rejected(self):
        self.config['execution_limits']['maximum_memory_bytes']=4*1024**3
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_missing_group_profile_is_rejected(self):
        del self.config['group_resource_profile']
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_old_binding_version_is_rejected(self):
        self.config['binding_version']=2
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_boolean_memory_cannot_be_a_quantity(self):
        self.config['execution_limits']['maximum_memory_bytes']=True
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_configuration_from_another_control_revision_is_rejected(self):
        self.config['binding_source_commit']='c'*40
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_configuration_case_must_match_the_index_key(self):
        self.config['id']+='different'
        with self.assertRaisesRegex(ValueError,'explicit_memory_profile'):self.check()

    def test_three_worker_proof_cannot_bind_ten(self):
        self.config['group_control_admission']['workers']=3
        with self.assertRaisesRegex(ValueError,'actual_control_binding'):self.check()

    def test_missing_window_cannot_replace_the_full_control(self):
        self.config['group_control_admission']['windows']=98
        with self.assertRaisesRegex(ValueError,'actual_control_binding'):self.check()

    def test_reader_cannot_claim_to_have_executed_a_control_model(self):
        self.config['group_control_admission']['models_executed_by_verifier']=True
        with self.assertRaisesRegex(ValueError,'actual_control_binding'):self.check()

    def test_control_pointer_of_another_attempt_is_rejected(self):
        self.config['group_control_admission']['control_pointer']['path']=pub.CONTROL_POINTER.replace('039cc70e','different')
        with self.assertRaisesRegex(ValueError,'actual_control_binding'):self.check()

    def test_control_pointer_digest_must_be_full_sha256(self):
        self.config['group_control_admission']['control_pointer']['sha256']='b'*8
        with self.assertRaisesRegex(ValueError,'actual_control_binding'):self.check()

    def test_ten_native_and_one_reader_is_the_explicit_publication_mode(self):
        self.assertIsNone(pub.publication_mode(self.mode))

    def test_serial_mode_cannot_be_relabelled_as_group_execution(self):
        self.mode['execution_mode']='serial'
        with self.assertRaisesRegex(ValueError,'execution_mode'):pub.publication_mode(self.mode)

    def test_three_workers_cannot_satisfy_the_new_publication(self):
        self.mode['native_workers']=3
        with self.assertRaisesRegex(ValueError,'execution_mode'):pub.publication_mode(self.mode)

    def test_ten_heavy_readers_are_not_part_of_the_memory_profile(self):
        self.mode['reader_parallelism']=10
        with self.assertRaisesRegex(ValueError,'execution_mode'):pub.publication_mode(self.mode)

    def test_old_serial_helper_branch_is_unchanged(self):
        self.assertEqual(legacy.BRANCH,'work/axone_timelearner/69-main-matrix-controller')
        self.assertEqual(pub.BRANCH,'work/axone_timelearner/77-main-group-controller')

    def test_serial_request_is_rejected_before_fetch_or_build(self):
        base=Path(os.environ['AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT']).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix='group-publication-',dir=base) as temp:
            root=Path(temp).resolve(strict=True);self.assertTrue(root.is_relative_to(base))
            request=root/'request.json';publication=root/'publication.json';out=root/'out.json'
            pub.write_new(request,{'kind':'axone_main_matrix_publication_request','schema_version':1,
                'branch':pub.BRANCH,'verifier_sha256':pub.sha(Path(pub.__file__).read_bytes())})
            pub.write_new(publication,{})
            with patch.object(pub,'git',side_effect=AssertionError('must not fetch in this rejection')):
                with self.assertRaisesRegex(ValueError,'request_contract'):
                    pub.verify(root,request,publication,pub.sha(request.read_bytes()),out)
            self.assertFalse(out.exists())

    def test_source_code_change_cannot_be_hidden_in_a_config_publication(self):
        names={pub.INDEX,pub.PROTOCOL}
        with self.assertRaisesRegex(ValueError,'code_changed'):
            pub.check_changes(['Bin','Scripts/StructTrain/AxoneTimeLearner/run_main_group_batch.py'],{n[4:] for n in names},names)


if __name__=='__main__':unittest.main()
