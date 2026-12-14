"""Test host admission and reader guards; never run a model."""
from copy import deepcopy
from unittest.mock import Mock
import unittest

from Scripts.StructTrain.TimeLearner.dendr_execution_profiles import test_profile as profile,GIB
from Scripts.StructTrain.TimeLearner.dendr_remote_campaign import phase_resources
from Scripts.StructTrain.TimeLearner.dendr_test_condition import read_locked_model
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class TestExecutionSafety(unittest.TestCase):
    def test_all_seven_profiles_charge_complete_local_restoration(self):
        for host in ('Elder','Jump12','M40','Worker4'):
            for frequency in (2000,20000):
                if host=='Worker4' and frequency==20000:continue
                p=profile(host,frequency);source=p['source_ceiling_bytes']
                self.assertTrue(p['executor_local_restoration'])
                self.assertGreaterEqual(p['worker_disk_bytes'],4*source)
                self.assertLessEqual(p['maximum_archive_bytes']+16*1024**2,p['primary_disk_bytes'])
                self.assertLess(p['native_memory_bytes'],p['worker_memory_bytes'])

    def test_M40_uses_Data_volume_and_preserves_its_primary_capacity(self):
        p=profile('M40',20000)
        self.assertTrue(p['base'].startswith('/media/user/Data/'))
        self.assertTrue(p['host_root'].startswith('/media/user/Data/'))
        self.assertEqual(p['primary_disk_bytes'],GIB)
        self.assertEqual(p['local_floor_bytes'],64*GIB)
        self.assertLessEqual(p['worker_disk_bytes'],96*GIB)

    def test_worker4_high_frequency_and_unknown_host_are_rejected(self):
        for host,frequency in [('Worker4',20000),('Other',2000),('Elder',1000)]:
            with self.assertRaises(ValueError):profile(host,frequency)

    def test_server_admission_charges_the_same_frozen_profile(self):
        for host in ('Elder','Jump12','M40','Worker4'):
            p=profile(host,2000)
            need=phase_resources(dict(kind='dendr_timelearner2_locked_condition_Test',schema_version=2,
                worker_host=host,execution_profile=p),host)
            self.assertEqual(need['memory'],p['worker_memory_bytes'])
            self.assertEqual(need['parent']+p['native_memory_bytes'],need['memory'])
            self.assertEqual(need['disk'],p['worker_disk_bytes'])
            self.assertEqual(need['primary'],p['primary_disk_bytes'])

    def test_source_reader_rejects_unreserved_or_released_Main_before_reading_DATA(self):
        valid=dict(state='held',demands=dict(slots=1,memory_bytes=GIB))
        for fault in ('slots','memory_bytes','released'):
            owned=deepcopy(valid)
            if fault=='released':owned['state']='released'
            else:owned['demands'][fault]=0
            main=Mock();main.owned_lease.return_value=owned
            with self.assertRaisesRegex(EvidenceError,'positive_owned_Main'):
                read_locked_model(None,{}, {},main,dict(token='invalid-fixture'))
            main.owned_lease.assert_called_once_with('invalid-fixture')

    def test_source_reader_cannot_change_locked_model_references(self):
        main=Mock();main.owned_lease.return_value=dict(state='held',demands=dict(slots=1,memory_bytes=GIB))
        with self.assertRaisesRegex(EvidenceError,'reference_not_locked'):
            read_locked_model(None,dict(sources=dict(Cal_result='saved',frozen_model='saved')),
                dict(Cal_result='different',physical_model='saved'),main,dict(token='fixture'))


if __name__=='__main__':unittest.main()
