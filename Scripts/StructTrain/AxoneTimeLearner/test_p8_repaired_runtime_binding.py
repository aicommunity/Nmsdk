"""New508 binding checks on actual records, without repeating old suites."""
import copy
import hashlib
import os
from pathlib import Path
import unittest

import p8_repaired_runtime_binding as binding


class RepairedRuntimeBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=binding.legacy.training.read(Path(os.environ['AXONE_P8_REPAIRED_BINDING_CONTEXT']).read_bytes())
        cls.authority=cls.context['authority'];cls.sources=cls.context['sources'];cls.input_root=Path(cls.context['input_root'])

    def load_ref(self,row):
        raw=Path(row['path']).read_bytes()
        self.assertEqual(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),{k:row[k] for k in ('bytes','sha256')})
        return binding.legacy.training.read(raw)

    def load_input(self,name):return (self.input_root/name).read_bytes()

    def source(self,n=0):
        ref=self.sources[n];return self.load_ref(ref),ref

    def candidate(self,n=0,loader=None,authority=None):
        source,ref=self.source(n)
        return binding.candidate(source,authority or self.authority,loader or self.load_ref,self.load_input,ref)

    def altered_loader(self,key,change):
        def loader(ref):
            value=self.load_ref(ref)
            if ref==self.authority[key]:change(value)
            return value
        return loader

    def test_all_seven_keep_physical_keys_and_exact_payload(self):
        keys=[]
        for n in range(7):
            source,ref=self.source(n);value=self.candidate(n)
            for key in ('planned_physical_execution_sha256','training_binding','calibration_declaration','input_records','source_evaluation_record'):
                self.assertEqual(value[key],source[key])
            self.assertTrue(binding.validate_candidate(value,source,self.authority,self.load_ref,self.load_input,ref))
            keys.append(value['planned_physical_execution_sha256'])
        self.assertEqual(len(set(keys)),7)

    def test_first_Train_remains_retained_and_six_cases_remain_new(self):
        values=[self.candidate(n) for n in range(7)]
        self.assertTrue(values[0]['existing_Train_requires_retained_continuation'])
        self.assertFalse(values[0]['new_TrainCal_execution_allowed'])
        self.assertEqual(sum(v['new_TrainCal_execution_allowed'] for v in values),6)
        self.assertTrue(all(v['Train_reexecution_allowed'] is False for v in values))

    def test_no_candidate_is_resource_or_execution_admission(self):
        for n in range(7):
            value=self.candidate(n)
            self.assertFalse(value['runtime_execution_allowed']);self.assertIsNone(value['actual_resource_ticket'])
            self.assertFalse(value['actual_native_execution_performed']);self.assertIsNone(value['actual_parent_archive'])

    def test_retained_first_Train_cannot_be_promoted(self):
        with self.assertRaisesRegex(ValueError,'accepted_Train_must_not_be_reexecuted'):
            binding.promote(self.candidate(),{},attempt_id='p8-hypothetical',case_id='p8_hypothetical',minimum_bytes=1)

    def test_new_runtime_cannot_use_previous_fingerprint(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.altered_loader('runtime_manifest',lambda v:v.update(runtime_fingerprint=binding.legacy.FINGERPRINT)))

    def test_unclosed508_owner_is_rejected(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.altered_loader('artifact_owner',lambda v:v.update(all_processes_closed=False)))

    def test_changed_compiled_epoch_is_rejected(self):
        def change(v):v['build_flags']['compiled_test_root']=binding.OLD_COMPILED
        with self.assertRaises(ValueError):self.candidate(loader=self.altered_loader('runtime_manifest',change))

    def test_missing_full_TrainCal_entry_is_rejected(self):
        def change(v):v['required_linked_ids'].remove(binding.legacy.TRAIN_ID)
        with self.assertRaises(ValueError):self.candidate(loader=self.altered_loader('artifact_proof',change))

    def test_constructor_equivalence_is_required(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.altered_loader('constructor_source_equivalence',lambda v:v.update(complete=False)))

    def test_changed_constructor_section_is_rejected(self):
        def change(v):v['equal_sections']['symmetric_constructor_body']['current']['sha256']='0'*64
        with self.assertRaises(ValueError):self.candidate(loader=self.altered_loader('constructor_source_equivalence',change))

    def test_constructor_evidence_cannot_be_swapped(self):
        def change(v):v['previous_constructor_reader']['sha256']='0'*64
        with self.assertRaises(ValueError):self.candidate(loader=self.altered_loader('constructor_source_equivalence',change))

    def test_first_claim_key_cannot_change(self):
        source,ref=self.source();value=self.candidate();value['planned_physical_execution_sha256']='0'*64
        with self.assertRaises(ValueError):binding.validate_candidate(value,source,self.authority,self.load_ref,self.load_input,ref)

    def test_Cal_packets_cannot_change(self):
        source,ref=self.source(1);value=self.candidate(1);value['calibration_declaration']['trials'][0]['isi_s'][0]+=.001
        with self.assertRaises(ValueError):binding.validate_candidate(value,source,self.authority,self.load_ref,self.load_input,ref)

    def test_Test_is_kept_separate(self):
        for n in range(7):
            source,_=self.source(n);value=self.candidate(n)
            self.assertFalse(value['independent_Test_available_to_training']);self.assertNotIn('evaluation_declaration',value)
            self.assertEqual(source['source_evaluation_record'],value['source_evaluation_record'])

    def test_envelope_covers_declared_maxima_and_keeps_physical_clock(self):
        for n in range(7):
            source,_=self.source(n);value=binding.envelope(source)
            self.assertEqual(value['declared_TrainCal_root_samples'],30001*value['declared_TrainCal_windows'])
            self.assertGreaterEqual(value['Native_maximum_wall_seconds'],600*value['declared_TrainCal_windows'])
            self.assertEqual(value['physical_frequency_hz'],20000);self.assertEqual(value['physical_end_tick'],30000)
            self.assertFalse(value['evaluation_included_in_TrainCal_admission'])

    def test_existing24h_backend_does_not_admit_overlong_declared_budget(self):
        for n in range(1,7):
            value=self.candidate(n);self.assertTrue(value['wall_time_envelope']['separately_qualified_long_wall_backend_required'])
            with self.assertRaisesRegex(ValueError,'whole_execution_exceeds_current_backend'):
                binding.promote(value,{},attempt_id='p8-hypothetical',case_id=value['id'],minimum_bytes=1)

    def test_envelope_refuses_unsafe_or_nonfinite_margin(self):
        source,_=self.source()
        for arguments in (dict(seconds_per_window=100),dict(slowdown_factor=1),dict(slowdown_factor=float('nan')),
                          dict(seconds_per_window=float('inf')),dict(seconds_per_window=1000000)):
            with self.assertRaises(ValueError):binding.envelope(source,**arguments)
