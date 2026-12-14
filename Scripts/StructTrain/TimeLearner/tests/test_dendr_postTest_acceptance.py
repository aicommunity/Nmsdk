"""Synthetic metadata faults only; these tests grant no scientific admission."""
from copy import deepcopy
from unittest.mock import Mock,patch
import unittest

from Scripts.StructTrain.TimeLearner.dendr_postTest_acceptance import collect,check_case,index_join,stage
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class ArchivedPostTestAcceptance(unittest.TestCase):
    def test_partial_inventory_cannot_stage_a_packet_or_read_sources(self):
        context=Mock()
        with self.assertRaisesRegex(EvidenceError,'exact_160_unique'):
            stage(None,context,{},{},[],'unstarted','Worker4')
        context.checked.assert_not_called()

    def case(self):
        proposal={'synthetic':'proposal'};model={'synthetic':'model'};Cal={'synthetic':'Cal'}
        row=dict(condition_id='cell_b',frequency_hz=2000,frozen_revision='a'*64,frozen_threshold=1.,
            calibration_success=False,training_converged=False)
        item=dict(selection_row=row,sources=dict(Cal_result=Cal,frozen_model=model),Cal_physical_windows=17)
        phases={}
        for phase in ('Test','Historical'):
            names=['matrix_0']+([f'test_{i:03}' for i in range(256)] if phase=='Test' else [f'matrix_{i}' for i in range(1,8)])
            trials=[dict(sample_id=n,label='target' if n=='matrix_0' else 'foil',
                classification='FN' if n=='matrix_0' else 'TN') for n in names]
            phases[phase]=dict(kind='dendr_timelearner2_independent_evaluation',phase=phase,physical_windows=len(names),
                full_primary_checked=True,actual_source_intervals_checked=True,metrics=dict(validity='valid',
                model_revision='a'*64,effective_threshold=1.,trials=trials))
        phases['ColdTarget']=dict(kind='dendr_timelearner2_single_cold_target_control',classification='FN',
            physical_windows=1,full_primary_checked=True,multilabel_criterion_assessed=False,model_revision='a'*64)
        science=dict(kind='dendr_timelearner2_locked_Test_result',schema_version=1,condition_id='cell_b',frequency_hz=2000,
            variant_proposal=proposal,Cal_result=Cal,frozen_model=model,frozen_model_revision='a'*64,
            calibration_success=False,diagnostic_training=True,scientific_trains=0,native_execution_attested_separately=True,
            threshold_or_variant_changed=False,original_Train_or_Cal_changed=False,new_physical_windows=266,
            Cal_physical_windows=17,total_evaluation_physical_windows=283,**deepcopy(phases))
        terminal=dict(kind='dendr_timelearner2_locked_Test_terminal',execution='completed',validity='valid',
            scientific_trains=0,condition_id='cell_b',frequency_hz=2000,total_evaluation_physical_windows=283)
        return science,terminal,phases,item,proposal

    def test_partial_or_duplicate_inventory_reads_no_Test_sources(self):
        for jobs in ([],['job'+str(i) for i in range(159)],['job'+str(i) for i in range(161)],['same']*160):
            context=Mock();main=Mock()
            with self.subTest(count=len(jobs)),self.assertRaisesRegex(EvidenceError,'exact_160_unique'):
                collect(context,[],{},{},jobs,main,{})
            main.owned_lease.assert_not_called();context.checked.assert_not_called()

    def test_zero_quantity_lease_cannot_read_or_publish_Test_sources(self):
        for demands in (dict(slots=0,memory_bytes=8*1024**3),dict(slots=1,memory_bytes=0)):
            context=Mock();main=Mock();main.owned_lease.return_value=dict(state='held',demands=demands)
            with patch('Scripts.StructTrain.TimeLearner.dendr_postTest_acceptance.sys.platform','linux'):
                with self.assertRaisesRegex(EvidenceError,'positive_owned_Main'):
                    collect(context,[],{},{},['job'+str(i) for i in range(160)],main,dict(token='synthetic'))
            context.checked.assert_not_called()

    def test_valid_negative_recognition_is_preserved(self):
        r=check_case(*self.case());self.assertEqual(r['result']['metrics']['trials'][0]['classification'],'FN')

    def test_changed_frozen_model_or_threshold_is_rejected(self):
        for fault in ('model','Cal','proposal','threshold'):
            science,end,phases,item,proposal=self.case()
            if fault=='model':science['frozen_model']={'synthetic':'other'}
            elif fault=='Cal':science['Cal_result']={'synthetic':'other'}
            elif fault=='proposal':science['variant_proposal']={'synthetic':'other'}
            else:
                science['Test']['metrics']['effective_threshold']=.5;phases['Test']['metrics']['effective_threshold']=.5
            with self.subTest(fault=fault),self.assertRaises(EvidenceError):check_case(science,end,phases,item,proposal)

    def test_missing_Historical_or_cold_window_prevents_complete_acceptance(self):
        for phase in ('Historical','ColdTarget'):
            science,end,phases,item,proposal=self.case();phases[phase]['physical_windows']-=1
            with self.subTest(phase=phase),self.assertRaisesRegex(EvidenceError,'complete_phase'):
                check_case(science,end,phases,item,proposal)

    def test_B_models_require_exact_Test_and_Historical_pattern_ids_too(self):
        for phase in ('Test','Historical'):
            science,end,phases,item,proposal=self.case()
            for value in (science[phase],phases[phase]):value['metrics']['trials'][-1]['sample_id']='foreign_pattern'
            with self.subTest(phase=phase),self.assertRaisesRegex(EvidenceError,'complete_pattern_inventory'):
                check_case(science,end,phases,item,proposal)

    def test_excessive_windows_and_changed_calibration_status_are_rejected(self):
        for fault in ('budget','Cal_status','diagnostic_status'):
            science,end,phases,item,proposal=self.case()
            if fault=='budget':science['new_physical_windows']=267
            elif fault=='Cal_status':science['calibration_success']=True
            else:science['diagnostic_training']=False
            with self.subTest(fault=fault),self.assertRaises(EvidenceError):check_case(science,end,phases,item,proposal)

    def test_embedded_result_cannot_replace_different_archived_member(self):
        with self.assertRaisesRegex(EvidenceError,'archived_member_join'):
            index_join(dict(members={'controller/result.json':dict(bytes=3,sha256='a'*64)}),
                'controller/result.json',dict(bytes=3,sha256='b'*64))
