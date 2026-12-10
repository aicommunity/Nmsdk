"""Executor-specific storage roots must remain exact before any deletion."""
from pathlib import Path
import unittest
from Scripts.StructTrain.TimeLearner.dendr_retire_case import replica_root_for_host

class RetirementLayouts(unittest.TestCase):
    def test_m40_uses_native_Data4_mount(self):
        self.assertEqual(replica_root_for_host('/media/user/Data/TimeLearnerRefactor'),
            Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Data')))

    def test_other_admitted_executors_use_shared_Data4_mount(self):
        for host in ('/home/user/timelearner-refactor','/home/user/Nmsdk-experiments'):
            with self.subTest(host=host):
                self.assertEqual(replica_root_for_host(host),Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data')))

    def test_unknown_executor_cannot_select_storage(self):
        for host in ('/tmp/TimeLearnerRefactor','/media/user/Data/OtherStudy','/home/user'):
            with self.subTest(host=host),self.assertRaisesRegex(ValueError,'retire_unknown_executor_layout'):
                replica_root_for_host(host)
