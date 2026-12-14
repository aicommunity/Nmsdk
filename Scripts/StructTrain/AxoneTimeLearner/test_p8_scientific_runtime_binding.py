"""New binding checks on actual retained491/493 records and seven Git cases."""
import copy
import hashlib
import os
from pathlib import Path
import unittest

import p8_scientific_runtime_binding as binding
import p8_training_input_bindings as training


class ScientificRuntimeBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=training.read(Path(os.environ['AXONE_P8_RUNTIME_BINDING_CONTEXT']).read_bytes())
        cls.authority=cls.context['authority'];cls.source_root=Path(cls.context['source_root'])
        cls.input_root=Path(cls.context['input_root'])

    def load_ref(self,ref):
        raw=Path(ref['path']).read_bytes()
        self.assertEqual({'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}, {k:ref[k] for k in ('bytes','sha256')})
        return training.read(raw)

    def load_input(self,name):return (self.input_root/name).read_bytes()

    def source(self,n=0):
        ref=self.context['sources'][n];return training.read(Path(ref['path']).read_bytes()),ref

    def candidate(self,n=0,loader=None):
        source,ref=self.source(n)
        return binding.candidate(source,self.authority,loader or self.load_ref,self.load_input,ref)

    def test_all_seven_keep_physical_keys_and_full_TrainCal_payload(self):
        keys=[]
        for n in range(7):
            source,ref=self.source(n);value=self.candidate(n)
            self.assertEqual(value['planned_physical_execution_sha256'],source['planned_physical_execution_sha256'])
            self.assertEqual(value['training_binding'],source['training_binding'])
            self.assertEqual(value['calibration_declaration'],source['calibration_declaration'])
            self.assertTrue(binding.validate_candidate(value,source,self.authority,self.load_ref,self.load_input,ref))
            keys.append(value['planned_physical_execution_sha256'])
        self.assertEqual(len(set(keys)),7)

    def test_candidate_grants_no_execution_and_has_no_resource_ticket(self):
        value=self.candidate();self.assertFalse(value['runtime_execution_allowed'])
        self.assertIsNone(value['actual_resource_ticket']);self.assertIsNone(value['actual_parent_archive'])
        self.assertFalse(value['actual_native_execution_performed']);self.assertFalse(value['scientific_P8_complete'])

    def test_Test_stays_separate(self):
        for n in range(7):
            source,_=self.source(n);value=self.candidate(n)
            self.assertFalse(value['independent_Test_available_to_training'])
            self.assertEqual(value['source_evaluation_record'],source['source_evaluation_record'])
            self.assertNotIn('evaluation_declaration',value)
            self.assertNotIn('independent_test_foils',value)

    def mutated_loader(self,key,change):
        def loader(ref):
            value=self.load_ref(ref)
            if ref==self.authority[key]:change(value)
            return value
        return loader

    def test_wrong_runtime_fingerprint_is_rejected(self):
        with self.assertRaises(ValueError):self.candidate(loader=self.mutated_loader('runtime_manifest',lambda v:v.update(runtime_fingerprint='0'*64)))

    def test_unclosed_artifact_owner_is_rejected(self):
        with self.assertRaises(ValueError):self.candidate(loader=self.mutated_loader('artifact_owner',lambda v:v.update(all_processes_closed=False)))

    def test_wrong_compiled_source_epoch_is_rejected(self):
        def change(v):v['build_flags']['compiled_test_root']='0'*40
        with self.assertRaises(ValueError):self.candidate(loader=self.mutated_loader('runtime_manifest',change))

    def test_missing_constructor_size_is_rejected(self):
        def change(v):v['reading']['sizes'].pop()
        with self.assertRaises(ValueError):self.candidate(loader=self.mutated_loader('constructor_reader',change))

    def test_missing_actual_fault_controls_is_rejected(self):
        with self.assertRaises(ValueError):self.candidate(loader=self.mutated_loader('constructor_reader',lambda v:v.update(controls_run=0)))

    def test_started_source_cannot_be_relabelled_as_candidate(self):
        value,ref=self.source();value['runtime_execution_allowed']=True
        with self.assertRaises(ValueError):binding.candidate(value,self.authority,self.load_ref,self.load_input,ref)

    def test_altered_candidate_cannot_change_training(self):
        source,ref=self.source();value=self.candidate();value['training_binding']['receiver_targets'][0]['original_row']['isi_s'][0]+=.001
        with self.assertRaises(ValueError):binding.validate_candidate(value,source,self.authority,self.load_ref,self.load_input,ref)

    def test_archive_hash_is_not_inferred_from_default_profile(self):
        value=copy.deepcopy(self.authority);value['receiver_archive']['sha256']='0'*64
        source,ref=self.source()
        with self.assertRaises(ValueError):binding.candidate(source,value,self.load_ref,self.load_input,ref)

    def test_promotion_rejects_foreign_or_invalid_resource_admission(self):
        candidate=self.candidate()
        # Transport fault fixture only, never a real reservation or Native.
        ticket=dict(kind='axone_main_disk_reservation',attempt_id='p8-hypothetical',case_id=candidate['id'],purpose='analysis',
            reserved_bytes=8*1024**3,root_commit='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
            storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',volume_serial='CC129017')
        admission=dict(kind='axone_main_disk_admission',schema_version=1,ticket=ticket,native_worker_lock_still_required=True)
        with self.assertRaises(ValueError):binding.promote(candidate,admission,attempt_id='p8-hypothetical',case_id=candidate['id'],minimum_bytes=8*1024**3)
        ticket['purpose']='native'
        with self.assertRaises(ValueError):binding.promote(candidate,admission,attempt_id='p8_invalid_attempt',case_id=candidate['id'],minimum_bytes=8*1024**3)
        ticket['volume_serial']='WRONG'
        with self.assertRaises(ValueError):binding.promote(candidate,admission,attempt_id='p8-hypothetical',case_id=candidate['id'],minimum_bytes=8*1024**3)
