"""In-memory metadata fixtures only, without Native pointers or model execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_arbor_transfer_batch as batch


class ArborTransferBatch(unittest.TestCase):
    def test_numeric_span_order(self):
        ids=batch.ordered(reversed(batch.t.design.ids()))
        self.assertEqual(ids,batch.t.design.ids());self.assertEqual(ids[0],'span25_uniform_managed')
        self.assertEqual(ids[-1],'span480_hetero_activity_frozen')

    def test_every_span_has_all_ten_training_outcomes(self):
        ids=batch.ordered(batch.t.design.ids())
        for span in (25,50,100,200,480):self.assertEqual(sum(v.startswith(f'span{span}_') for v in ids),10)

    def test_duplicate_condition_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'known_unique_ids'):batch.ordered([batch.t.design.ids()[0]]*2)

    def test_foreign_condition_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'known_unique_ids'):batch.ordered(['classic_span25'])

    def test_subset_preserves_declared_order(self):
        self.assertEqual(batch.ordered(['span480_uniform_managed','span25_hetero_activity_frozen']),
            ['span25_hetero_activity_frozen','span480_uniform_managed'])

    def test_attempt_ordinal_matches_single_case_dispatcher(self):
        index={'configurations':{key:{} for key in reversed(batch.t.design.ids())}}
        for key in batch.t.design.ids():
            expected=f'atx-12345678-{sorted(index["configurations"]).index(key):03d}-01'
            self.assertEqual(batch.attempt(index,'12345678'+'0'*32,key),expected)

    def test_unknown_attempt_cannot_be_allocated(self):
        with self.assertRaisesRegex(RuntimeError,'unknown_condition'):batch.attempt({'configurations':{}},'a'*40,'unknown')

    def fixtures(self):
        # A compact value-level example; no archive files or process proofs.
        binding={'training_complete':False,'training_state':'OutsideTolerance',
            'native_pointer':{'manifest_sha256':'parent-native'},'analysis_pointer':{'manifest_sha256':'parent-analysis'}}
        native={'manifest':{'sha256':'metadata-native'}}
        value={'kind':'axone_trained_arbor_transfer_analysis','analysis_complete':True,'native_execution_verified':True,
            'model_executed':False,'classification_evaluated':False,'condition_id':'span25_uniform_teacher_plastic',
            'source_closure':{'root':{'head':'metadata-source'}},'windows':3,'samples':90003,'signal_values':990033,
            'all_three_raw_recordings_bytewise_equal':True,'native_manifest_sha256':'metadata-native','training_complete':False,
            'training_state':'OutsideTolerance','parent_native_manifest_sha256':'parent-native',
            'parent_analysis_manifest_sha256':'parent-analysis','mutation_checks':[{'id':k,'rejected':True} for k in sorted(batch.MUTATIONS)]}
        return value,native,binding

    def check(self,value,native,binding):
        batch.checked_analysis(value,'span25_uniform_teacher_plastic','metadata-source',native,binding)

    def test_negative_training_does_not_exclude_a_transfer_outcome(self):
        self.check(*self.fixtures())

    def test_training_result_cannot_be_relabelled(self):
        value,native,binding=self.fixtures();value['training_complete']=True
        with self.assertRaisesRegex(RuntimeError,'parent_lineage'):self.check(value,native,binding)

    def test_same_samples_but_two_windows_is_rejected(self):
        value,native,binding=self.fixtures();value['windows']=2
        with self.assertRaisesRegex(RuntimeError,'three_complete_windows'):self.check(value,native,binding)

    def test_short_recording_is_rejected(self):
        value,native,binding=self.fixtures();value['samples']-=1
        with self.assertRaisesRegex(RuntimeError,'three_complete_windows'):self.check(value,native,binding)

    def test_wrong_parent_analysis_is_rejected(self):
        value,native,binding=self.fixtures();value['parent_analysis_manifest_sha256']='other-analysis'
        with self.assertRaisesRegex(RuntimeError,'parent_lineage'):self.check(value,native,binding)

    def test_wrong_execution_source_is_rejected(self):
        value,native,binding=self.fixtures();value['source_closure']['root']['head']='other-source'
        with self.assertRaisesRegex(RuntimeError,'analysis_scope'):self.check(value,native,binding)

    def test_parity_flag_is_required(self):
        value,native,binding=self.fixtures();value['all_three_raw_recordings_bytewise_equal']=False
        with self.assertRaisesRegex(RuntimeError,'three_complete_windows'):self.check(value,native,binding)

    def test_all_six_named_data_mutations_are_required(self):
        value,native,binding=self.fixtures();value['mutation_checks'].pop()
        with self.assertRaisesRegex(RuntimeError,'six_actual_data_mutations'):self.check(value,native,binding)

    def test_repeated_mutation_does_not_replace_missing_check(self):
        value,native,binding=self.fixtures();value['mutation_checks'][-1]=deepcopy(value['mutation_checks'][0])
        with self.assertRaisesRegex(RuntimeError,'six_actual_data_mutations'):self.check(value,native,binding)


if __name__=='__main__':unittest.main(verbosity=2)
