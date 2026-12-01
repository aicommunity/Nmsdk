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
import local_evaluation_group_publication as pub
import main_group_matrix_publication as legacy


class LocalGroupPublication(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.root='a'*40;self.case='span25_uniform_managed'
        self.config={'kind':'axone_all_spans_local_m4_evaluation_condition','id':self.case,'runtime_execution_allowed':True,
            'binding_source_commit':self.root,'binding_version':3,'group_resource_profile':pub.PROFILE,
            'execution_limits':{'maximum_memory_bytes':1024**3},'group_control_admission':{
                'kind':'axone_main_group_control_admission','current_root_commit':self.root,'workers':10,'windows':99,
                'models_executed_by_verifier':False,'control_root_commit':'039cc70ef5406b62e54f9e1208ce9a4a7dc756f1',
                'control_pointer':{'path':pub.CONTROL_POINTER,'bytes':1000,'sha256':'b'*64}}}
        self.mode={'execution_mode':pub.MODE,'native_workers':10,'reader_parallelism':1}

    def check(self):pub.group_configuration(self.config,self.root,self.case)

    def index(self):
        source=Path(os.environ['AXONE_LOCAL_PIPELINE_SOURCE_ROOT'])
        manifest=pub.read(source/(pub.BASE+'P6/all-spans-local-m4-evaluation-source-v3/manifest.json'))
        ids=[Path(r['workspace_path']).stem for r in manifest['condition_records']]
        return {'kind':'axone_all_spans_local_m4_evaluation_index','protocol_id':'P6-all-spans-local-m4-evaluation-v3',
            'runtime_execution_allowed':True,'bound_condition_ids':ids,
            'configurations':{key:{'workspace_path':pub.RUNTIME+key+'.json'} for key in ids},
            'training_inputs_records':{str(s):{'workspace_path':pub.RUNTIME+'inputs/span'+str(s)+'.json'} for s in (25,50,100,200,480)}}

    def test_exact_fifty_conditions_and_five_inputs_require_fifty_seven_files(self):
        index=self.index();self.assertEqual(len(pub.expected_names(index)),57)
        self.assertEqual(len(index['configurations']),50)
        self.assertEqual(set(index['training_inputs_records']),{'25','50','100','200','480'})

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
        self.assertEqual(legacy.BRANCH,'work/axone_timelearner/77-main-group-controller')
        self.assertEqual(pub.BRANCH,'work/axone_timelearner/81-local-evaluation-group-controller')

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


    def test_missing_duration_input_is_rejected(self):
        value=self.index();del value['training_inputs_records']['25']
        with self.assertRaisesRegex(ValueError,'five_training_inputs'):pub.expected_names(value)
    def test_configuration_cannot_point_to_another_case(self):
        value=self.index();key=next(iter(value['configurations']));value['configurations'][key]['workspace_path']=pub.RUNTIME+'different.json'
        with self.assertRaisesRegex(ValueError,'configuration_path'):pub.expected_names(value)
    def test_input_cannot_point_to_another_duration(self):
        value=self.index();value['training_inputs_records']['25']['workspace_path']=pub.RUNTIME+'inputs/span50.json'
        with self.assertRaisesRegex(ValueError,'training_inputs_path'):pub.expected_names(value)
    def test_duplicate_bound_case_cannot_fill_fifty(self):
        value=self.index();value['bound_condition_ids'][-1]=value['bound_condition_ids'][0]
        with self.assertRaisesRegex(ValueError,'fifty_conditions'):pub.expected_names(value)
    def test_missing_negative_outcome_cannot_be_ignored(self):
        value=self.index();key='span25_uniform_activity_frozen';del value['configurations'][key]
        with self.assertRaisesRegex(ValueError,'fifty_conditions'):pub.expected_names(value)

    def test_rebinding_can_preserve_all_five_p5_input_blobs(self):
        names=pub.expected_names(self.index());changed={n[4:] for n in names if '/inputs/'not in n}
        self.assertEqual(len(changed),52);self.assertIsNone(pub.check_changes(['Bin'],changed,names))
    def test_one_unchanged_input_does_not_require_a_spurious_git_change(self):
        names=pub.expected_names(self.index());changed={n[4:] for n in names}-{(pub.RUNTIME+'inputs/span25.json')[4:]}
        self.assertIsNone(pub.check_changes(['Bin'],changed,names))
    def test_a_condition_cannot_be_omitted_from_the_rebinding_diff(self):
        names=pub.expected_names(self.index());changed={n[4:] for n in names}-{(pub.RUNTIME+self.case+'.json')[4:]}
        with self.assertRaisesRegex(ValueError,'publication_bin_changes'):pub.check_changes(['Bin'],changed,names)
    def test_an_unchanged_index_cannot_hide_a_rebinding(self):
        names=pub.expected_names(self.index());changed={n[4:] for n in names}-{pub.INDEX[4:]}
        with self.assertRaisesRegex(ValueError,'publication_bin_changes'):pub.check_changes(['Bin'],changed,names)
    def test_a_file_outside_the_fifty_seven_cannot_be_published(self):
        names=pub.expected_names(self.index());changed={n[4:] for n in names}|{'Configs/unrelated.json'}
        with self.assertRaisesRegex(ValueError,'publication_bin_changes'):pub.check_changes(['Bin'],changed,names)

if __name__=='__main__':unittest.main()
