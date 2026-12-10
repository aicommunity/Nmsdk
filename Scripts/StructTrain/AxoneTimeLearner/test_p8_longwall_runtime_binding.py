"""New execution-profile tests on retained real cases; no scientific replay."""
import copy
import hashlib
import os
from pathlib import Path
import unittest

import p8_longwall_runtime_binding as binding


class LongWallBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=binding.legacy.training.read(Path(os.environ['AXONE_P8_LONGWALL_BINDING_CONTEXT']).read_bytes())
        cls.authority=cls.context['authority'];cls.sources=cls.context['sources'];cls.input_root=Path(cls.context['input_root'])

    def load_ref(self,row):
        raw=Path(row['path']).read_bytes()
        self.assertEqual(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),{k:row[k] for k in ('bytes','sha256')})
        return binding.legacy.training.read(raw)

    def input_bytes(self,name):return (self.input_root/name).read_bytes()

    def candidate(self,n=0,loader=None):
        row=self.sources[n]
        return binding.candidate(self.load_ref(row),self.authority,loader or self.load_ref,self.input_bytes,row)

    def changed(self,key,change):
        def loader(row):
            value=self.load_ref(row)
            if row==self.authority[key]:change(value)
            return value
        return loader

    def test_seven_cases_keep_all_input_bits_and_physical_keys(self):
        for n,row in enumerate(self.sources):
            source=self.load_ref(row);value=self.candidate(n)
            for key in ('planned_physical_execution_sha256','training_binding','calibration_declaration','input_records','source_evaluation_record'):
                self.assertEqual(value[key],source[key])
            self.assertTrue(binding.validate_candidate(value,source,self.authority,self.load_ref,self.input_bytes,row))

    def test_retained_Train_remains_blocked_and_six_cases_remain_unexecuted(self):
        values=[self.candidate(n) for n in range(7)]
        self.assertFalse(values[0]['new_TrainCal_execution_allowed'])
        self.assertEqual(sum(v['new_TrainCal_execution_allowed'] for v in values),6)
        for value in values:
            self.assertFalse(value['runtime_execution_allowed']);self.assertIsNone(value['actual_resource_ticket'])
            self.assertFalse(value['actual_native_execution_performed']);self.assertFalse(value['Train_reexecution_allowed'])

    def test_whole_budgets_are_admitted_by_qualified_backend_not_fixture_budget(self):
        for n in range(7):
            value=self.candidate(n);env=value['wall_time_envelope']
            self.assertIn(env['declared_TrainCal_windows'],(180,312))
            self.assertEqual(env['Native_maximum_wall_seconds'],600*env['declared_TrainCal_windows'])
            self.assertEqual(env['outer_maximum_wall_seconds'],env['Native_maximum_wall_seconds']+10800)
            self.assertIn(env['separate_evaluation_windows'],(266,268))
            self.assertTrue(env['current_backend_admits_declared_TrainCal'])
            self.assertEqual(env['current_windows_backend_maximum_wall_seconds'],604800)
            self.assertFalse(env['separately_qualified_long_wall_backend_required'])
            self.assertFalse(env['evaluation_included_in_TrainCal_admission'])

    def test_retained_Train_cannot_be_promoted(self):
        with self.assertRaisesRegex(ValueError,'accepted_Train_must_not_be_reexecuted'):
            binding.promote(self.candidate(),{},attempt_id='p8-hypothetical',case_id='p8_hypothetical',minimum_bytes=1)

    def test_unqualified_platform_is_rejected(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.changed('platform_reader',lambda v:v.update(platform_capability_qualified=False)))

    def test_unclosed_independent_reader_is_rejected(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.changed('platform_owner',lambda v:v.update(all_processes_closed=False)))

    def test_changed_binary_is_rejected(self):
        def change(v):v['executable']['sha256']='0'*64
        with self.assertRaises(ValueError):self.candidate(loader=self.changed('runtime_manifest',change))

    def test_old24h_profile_cannot_claim_long_wall_admission(self):
        def change(v):v['build_flags']['windows_maximum_wall_seconds']='86400'
        with self.assertRaises(ValueError):self.candidate(loader=self.changed('runtime_manifest',change))

    def test_platform_cannot_attest_scientific_case(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.changed('platform_reader',lambda v:v.update(scientific_case_execution_admitted=True)))

    def test_changed_physical_key_is_rejected(self):
        row=self.sources[1];source=self.load_ref(row);value=self.candidate(1);value['planned_physical_execution_sha256']='0'*64
        with self.assertRaises(ValueError):binding.validate_candidate(value,source,self.authority,self.load_ref,self.input_bytes,row)

    def test_previous_runtime_fingerprint_is_rejected(self):
        with self.assertRaises(ValueError):
            self.candidate(loader=self.changed('runtime_manifest',lambda v:v.update(runtime_fingerprint=binding.repaired.FINGERPRINT)))

    def test_qualified_platform_cannot_replace_actual_resource_ticket(self):
        value=self.candidate(1)
        with self.assertRaises((ValueError,KeyError)):
            binding.promote(value,{},attempt_id='p8-hypothetical',case_id=value['id'],minimum_bytes=1)


if __name__=='__main__':unittest.main()
