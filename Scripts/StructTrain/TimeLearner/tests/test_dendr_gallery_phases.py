"""Gallery metadata cannot substitute a phase, missing windows or a Test lock."""
from copy import deepcopy
import unittest
from Scripts.StructTrain.TimeLearner.dendr_gallery_phases import profile,check_phase,source_is_compatible
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class RetainedPhaseContracts(unittest.TestCase):
    def test_Worker4_Cal_fits_existing_disk_capacity_without_expansion(self):
        for phase in ('characterisation','candidate','confirmation'):
            p=profile(phase,'Worker4')
            self.assertEqual(p['observations'],17)
            self.assertLessEqual(p['worker_disk_bytes'],24*1024**3)
            self.assertLessEqual(p['publisher_disk_bytes'],24*1024**3)
            self.assertGreaterEqual(p['worker_disk_bytes'],3*p['source_expanded_ceiling_bytes']+4*1024**3)
            self.assertGreaterEqual(p['publisher_disk_bytes'],2*p['gallery_expanded_ceiling_bytes'])

    def test_Worker4_does_not_inherit_Test_or_control_admission(self):
        for phase in ('Test','Historical','ColdTarget'):
            with self.subTest(phase=phase),self.assertRaisesRegex(EvidenceError,'Worker4_only_Cal'):
                profile(phase,'Worker4')
        with self.assertRaisesRegex(EvidenceError,'unknown_executor'):profile('characterisation','unknown')

    def test_Elder_M40_profiles_remain_identical_for_all_retained_phases(self):
        for phase in ('characterisation','candidate','confirmation','Test','Historical','ColdTarget'):
            self.assertEqual(profile(phase,'Elder'),profile(phase,'M40'))

    def test_exact_finite_inventory_and_separate_plot_budget(self):
        expected={'characterisation':17,'candidate':17,'confirmation':17,'Test':257,'Historical':8,'ColdTarget':1}
        for phase,n in expected.items():
            p=profile(phase)
            self.assertEqual(p['observations'],n)
            self.assertGreaterEqual(p['worker_disk_bytes'],3*p['source_expanded_ceiling_bytes'])
            self.assertGreaterEqual(p['publisher_disk_bytes'],2*p['gallery_expanded_ceiling_bytes'])
            self.assertLess(p['maximum_archive_bytes'],p['primary_disk_bytes'])
        with self.assertRaises(EvidenceError):profile('Train')

    def test_Cal_cannot_supply_Test_or_missing_confirmation(self):
        cal=dict(kind='dendr_timelearner2_Cal_result',physical_windows=17,Test_launched=False,scientific_trains=0)
        source_is_compatible(cal,'characterisation')
        for phase in ('candidate','confirmation','Test','Historical','ColdTarget'):
            with self.subTest(phase=phase),self.assertRaises((EvidenceError,KeyError)):
                source_is_compatible(cal,phase)

    def test_phase_swap_incomplete_source_and_count_are_rejected(self):
        real_shape=dict(kind='dendr_timelearner2_independent_evaluation',phase='Historical',physical_windows=8,
            full_primary_checked=True,metrics=dict(validity='valid',trials=[{}]*8))
        check_phase(real_shape,'Historical')
        for field,value in [('phase','Test'),('physical_windows',7),('full_primary_checked',False)]:
            changed=deepcopy(real_shape);changed[field]=value
            with self.subTest(field=field),self.assertRaises(EvidenceError):check_phase(changed,'Historical')

    def test_cold_single_target_does_not_claim_multilabel_performance(self):
        cold=dict(kind='dendr_timelearner2_single_cold_target_control',physical_windows=1,
            full_primary_checked=True,classification='FN',multilabel_criterion_assessed=False)
        check_phase(cold,'ColdTarget')
        cold['multilabel_criterion_assessed']=True
        with self.assertRaises(EvidenceError):check_phase(cold,'ColdTarget')

    def test_changed_threshold_and_extra_evaluation_windows_prohibit_Test_gallery(self):
        t=dict(kind='dendr_timelearner2_locked_Test_result',scientific_trains=0,new_physical_windows=266,
            Cal_physical_windows=51,total_evaluation_physical_windows=317,
            threshold_or_variant_changed=False,original_Train_or_Cal_changed=False)
        source_is_compatible(t,'Test')
        for field,value in [('threshold_or_variant_changed',True),('new_physical_windows',267),
            ('total_evaluation_physical_windows',318),('original_Train_or_Cal_changed',True)]:
            changed=dict(t);changed[field]=value
            with self.subTest(field=field),self.assertRaises(EvidenceError):source_is_compatible(changed,'Test')
